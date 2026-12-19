package dev.aether.panel.combat;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.decoration.ArmorStandEntity;
import net.minecraft.entity.effect.StatusEffects;
import net.minecraft.entity.mob.Monster;
import net.minecraft.entity.passive.AnimalEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.network.packet.c2s.play.PlayerMoveC2SPacket;
import net.minecraft.registry.tag.ItemTags;
import net.minecraft.util.Hand;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.RaycastContext;

import java.util.Comparator;

/**
 * KillAura module for Fabric 1.21.4 (Yarn).
 *
 * Подключение: вызывай {@link #onTick()} каждый тик клиента
 * (ClientTickEvents.START_CLIENT_TICK — тогда поворот попадёт в пакет этого же тика)
 * и {@link #toggle()} по хоткею / из меню модулей.
 */
public final class KillAura {

    public static final KillAura INSTANCE = new KillAura();

    // ---------------------------------------------------------------- режимы

    public enum CritMode {
        /** Критов не требуем: бьём, как только прошёл кулдаун. */
        OFF,
        /** Бьём ТОЛЬКО когда удар будет критическим. В остальное время ждём. */
        ONLY_CRITS,
        /** Если можно крит — бьём критом. Если крит сейчас невозможен (на земле, в воде,
         *  на лестнице, спринт) — бьём обычно сразу. Если игрок в прыжке и ещё поднимается —
         *  ждём падения, но не дольше smartMaxWaitTicks. */
        SMART_CRITS
    }

    public enum RotationMode {
        /** Не поворачиваем камеру и не шлём поворот. Просто бьём цель. */
        NONE,
        /** Мгновенно наводим камеру на цель. */
        SNAP,
        /** Плавно доворачиваем камеру (rotationSpeed градусов за тик), бьём когда навелись. */
        SMOOTH,
        /** Камера не двигается: перед ударом шлём серверу поворот на цель, после — возвращаем. */
        SILENT
    }

    public enum Priority { DISTANCE, HEALTH, ANGLE }

    public enum AimPoint { CLOSEST_POINT, BODY_CENTER, HEAD }

    // ---------------------------------------------------------------- настройки

    public static final class Settings {
        // --- цели
        public double range = 3.0;               // дальность до ближайшей точки хитбокса, блоки (ваниль ~3.0)
        public double fov = 360.0;               // горизонтальный угол обзора, градусы (360 = вокруг)
        public Priority priority = Priority.DISTANCE;
        public boolean attackPlayers = true;
        public boolean attackHostile = true;     // мобы-монстры
        public boolean attackAnimals = false;
        public boolean attackInvisible = false;
        public boolean throughWalls = false;     // false = цель за блоками не бьём

        // --- удар
        public float cooldownThreshold = 0.95f;  // 0.5..1.0, готовность кулдаута оружия
        public boolean requireWeapon = false;    // true = работать только с мечом/топором в руке
        public boolean pauseInScreens = true;    // не бить с открытым меню/инвентарём
        public boolean pauseWhileUsingItem = true; // не бить, пока ешь/блокируешь

        // --- криты
        public CritMode critMode = CritMode.SMART_CRITS;
        public int smartMaxWaitTicks = 12;       // SMART: сколько тиков ждать падения

        // --- ротация
        public RotationMode rotationMode = RotationMode.SILENT;
        public AimPoint aimPoint = AimPoint.CLOSEST_POINT;
        public float rotationSpeed = 40.0f;      // SMOOTH: макс. градусов за тик
        public float aimTolerance = 8.0f;        // SMOOTH: бьём, если до цели осталось не больше N градусов
    }

    public final Settings s = new Settings();

    /**
     * Ваниль: крит невозможен во время спринта. Вынесено в константу — если на твоей
     * сборке поведение другое, поставь false и проверь на практике.
     */
    private static final boolean CRIT_BLOCKED_BY_SPRINT = true;

    // ---------------------------------------------------------------- состояние

    private boolean enabled;
    private int smartWaitTicks;
    private LivingEntity target;

    private KillAura() {}

    public boolean isEnabled() { return enabled; }

    public LivingEntity getTarget() { return target; }

    public void toggle() {
        enabled = !enabled;
        reset();
    }

    public void setEnabled(boolean value) {
        enabled = value;
        reset();
    }

    private void reset() {
        smartWaitTicks = 0;
        target = null;
    }

    // ---------------------------------------------------------------- тик

    public void onTick() {
        MinecraftClient mc = MinecraftClient.getInstance();
        ClientPlayerEntity p = mc.player;
        ClientWorld w = mc.world;
        target = null;

        if (!enabled || p == null || w == null
                || mc.interactionManager == null || mc.getNetworkHandler() == null) {
            smartWaitTicks = 0;
            return;
        }
        if (!p.isAlive() || p.isSpectator()) return;
        if (s.pauseInScreens && mc.currentScreen != null) return;
        if (s.pauseWhileUsingItem && p.isUsingItem()) return;
        if (s.requireWeapon && !holdingWeapon(p)) return;

        LivingEntity best = findTarget(p, w);
        if (best == null) {
            smartWaitTicks = 0;
            return;
        }
        target = best;

        Vec3d eye = p.getEyePos();
        Vec3d aim = aimPoint(eye, best);
        float[] rot = rotationTo(eye, aim);

        // 1) Ротация (SNAP/SMOOTH двигают камеру каждый тик, пока есть цель)
        boolean aimed = true;
        switch (s.rotationMode) {
            case SNAP -> {
                p.setYaw(rot[0]);
                p.setPitch(rot[1]);
            }
            case SMOOTH -> {
                float dYaw = MathHelper.wrapDegrees(rot[0] - p.getYaw());
                float dPitch = rot[1] - p.getPitch();
                float step = Math.max(1.0f, s.rotationSpeed);
                p.setYaw(p.getYaw() + MathHelper.clamp(dYaw, -step, step));
                p.setPitch(MathHelper.clamp(
                        p.getPitch() + MathHelper.clamp(dPitch, -step, step), -90.0f, 90.0f));
                float restYaw = Math.abs(MathHelper.wrapDegrees(rot[0] - p.getYaw()));
                float restPitch = Math.abs(rot[1] - p.getPitch());
                aimed = restYaw <= s.aimTolerance && restPitch <= s.aimTolerance;
            }
            default -> { /* NONE, SILENT: камеру не трогаем */ }
        }
        if (!aimed) return;

        // 2) Кулдаун оружия
        if (p.getAttackCooldownProgress(0.5f) < s.cooldownThreshold) {
            return;
        }

        // 3) Логика критов
        if (!critAllowsAttack(p)) return;

        // 4) Удар
        if (s.rotationMode == RotationMode.SILENT) {
            sendLook(mc, p, rot[0], rot[1]);
        }
        mc.interactionManager.attackEntity(p, best);
        p.swingHand(Hand.MAIN_HAND);
        if (s.rotationMode == RotationMode.SILENT) {
            sendLook(mc, p, p.getYaw(), p.getPitch()); // вернуть серверу реальный поворот
        }
        smartWaitTicks = 0;
    }

    // ---------------------------------------------------------------- криты

    private boolean critAllowsAttack(ClientPlayerEntity p) {
        switch (s.critMode) {
            case OFF:
                return true;
            case ONLY_CRITS:
                return canCritNow(p);
            case SMART_CRITS:
                if (canCritNow(p)) return true;
                if (critImpossibleNow(p)) return true;      // нет смысла ждать
                smartWaitTicks++;                            // в прыжке, ещё не падаем
                return smartWaitTicks > s.smartMaxWaitTicks; // таймаут ожидания
            default:
                return true;
        }
    }

    /** Условия ванильного крита (по моим знаниям; проверь на своей сборке). */
    private boolean canCritNow(ClientPlayerEntity p) {
        return (double) p.fallDistance > 0.0
                && !p.isOnGround()
                && !p.isClimbing()
                && !p.isTouchingWater()
                && !p.hasStatusEffect(StatusEffects.BLINDNESS)
                && !p.hasVehicle()
                && !(CRIT_BLOCKED_BY_SPRINT && p.isSprinting());
    }

    /** Ситуации, когда крит сейчас не получится и ждать его бессмысленно. */
    private boolean critImpossibleNow(ClientPlayerEntity p) {
        return p.isOnGround()
                || p.isClimbing()
                || p.isTouchingWater()
                || p.isInLava()
                || p.hasVehicle()
                || p.hasStatusEffect(StatusEffects.BLINDNESS)
                || p.getAbilities().flying
                || (CRIT_BLOCKED_BY_SPRINT && p.isSprinting());
    }

    // ---------------------------------------------------------------- цели

    private LivingEntity findTarget(ClientPlayerEntity p, ClientWorld w) {
        Vec3d eye = p.getEyePos();
        double maxRange = Math.max(0.5, s.range);
        Box search = p.getBoundingBox().expand(maxRange + 1.0);

        Comparator<LivingEntity> cmp = switch (s.priority) {
            case DISTANCE -> Comparator.comparingDouble(e -> distanceTo(eye, e));
            case HEALTH -> Comparator.comparingDouble(LivingEntity::getHealth);
            case ANGLE -> Comparator.comparingDouble(e -> yawDelta(p, eye, e));
        };

        return w.getOtherEntities(p, search, e -> isValidTarget(p, e)).stream()
                .map(e -> (LivingEntity) e)
                .filter(e -> distanceTo(eye, e) <= maxRange)
                .filter(e -> s.fov >= 360.0 || yawDelta(p, eye, e) <= s.fov / 2.0)
                .filter(e -> s.throughWalls || canSee(p, w, eye, e))
                .min(cmp)
                .orElse(null);
    }

    private boolean isValidTarget(ClientPlayerEntity p, Entity e) {
        if (!(e instanceof LivingEntity le) || e == p) return false;
        if (!le.isAlive() || le.isRemoved() || le.getHealth() <= 0.0f) return false;
        if (le instanceof ArmorStandEntity) return false;
        if (le.isInvisible() && !s.attackInvisible) return false;
        if (le instanceof PlayerEntity pe) return s.attackPlayers && !pe.isSpectator();
        if (le instanceof Monster) return s.attackHostile;
        if (le instanceof AnimalEntity) return s.attackAnimals;
        return false;
    }

    private boolean holdingWeapon(ClientPlayerEntity p) {
        return p.getMainHandStack().isIn(ItemTags.SWORDS) || p.getMainHandStack().isIn(ItemTags.AXES);
    }

    private boolean canSee(ClientPlayerEntity p, ClientWorld w, Vec3d eye, LivingEntity e) {
        Vec3d to = aimPoint(eye, e);
        RaycastContext ctx = new RaycastContext(eye, to,
                RaycastContext.ShapeType.COLLIDER, RaycastContext.FluidHandling.NONE, p);
        return w.raycast(ctx).getType() == HitResult.Type.MISS;
    }

    // ---------------------------------------------------------------- математика (чистые функции)
    // Система координат Minecraft: Y вверх, yaw 0 = +Z (юг), pitch -90 = вверх, градусы.

    private static Vec3d closestPoint(Vec3d eye, Box b) {
        return new Vec3d(
                MathHelper.clamp(eye.x, b.minX, b.maxX),
                MathHelper.clamp(eye.y, b.minY, b.maxY),
                MathHelper.clamp(eye.z, b.minZ, b.maxZ));
    }

    private static double distanceTo(Vec3d eye, LivingEntity e) {
        return eye.distanceTo(closestPoint(eye, e.getBoundingBox()));
    }

    private Vec3d aimPoint(Vec3d eye, LivingEntity e) {
        return switch (s.aimPoint) {
            case CLOSEST_POINT -> closestPoint(eye, e.getBoundingBox());
            case BODY_CENTER -> e.getBoundingBox().getCenter();
            case HEAD -> e.getEyePos();
        };
    }

    static float[] rotationTo(Vec3d from, Vec3d to) {
        double dx = to.x - from.x;
        double dy = to.y - from.y;
        double dz = to.z - from.z;
        double horizontal = Math.sqrt(dx * dx + dz * dz);
        float yaw = MathHelper.wrapDegrees((float) (Math.toDegrees(Math.atan2(dz, dx)) - 90.0));
        float pitch = MathHelper.clamp((float) -Math.toDegrees(Math.atan2(dy, horizontal)), -90.0f, 90.0f);
        return new float[]{yaw, pitch};
    }

    private double yawDelta(ClientPlayerEntity p, Vec3d eye, LivingEntity e) {
        float yawToTarget = rotationTo(eye, closestPoint(eye, e.getBoundingBox()))[0];
        return Math.abs(MathHelper.wrapDegrees(yawToTarget - p.getYaw()));
    }

    // ---------------------------------------------------------------- сеть

    private static void sendLook(MinecraftClient mc, ClientPlayerEntity p, float yaw, float pitch) {
        mc.getNetworkHandler().sendPacket(new PlayerMoveC2SPacket.LookAndOnGround(
                yaw, pitch, p.isOnGround(), p.horizontalCollision));
    }
}