package tempeststudios.hcautopsy;

import net.minecraft.server.level.ServerPlayer;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.loading.FMLPaths;
import net.neoforged.fml.loading.FMLEnvironment;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;

@Mod(value = "hcautopsy", dist = Dist.DEDICATED_SERVER)
public final class HCAutopsyNeoForge {
    public HCAutopsyNeoForge() {
        // Early JavaFML has no @Mod.dist and exposes the physical side as a field.
        try {
            if (FMLEnvironment.dist != Dist.DEDICATED_SERVER) {
                return;
            }
        } catch (NoSuchFieldError modernLoader) {
            // New loaders already select this entrypoint by @Mod.dist.
        }
        HCAutopsy.initialize(FMLPaths.CONFIGDIR.get());
        NeoForge.EVENT_BUS.addListener(RegisterCommandsEvent.class,
                event -> HCAutopsy.registerCommands(event.getDispatcher()));
        NeoForge.EVENT_BUS.addListener(ServerStartedEvent.class, event -> HCAutopsy.start(event.getServer()));
        NeoForge.EVENT_BUS.addListener(ServerStoppingEvent.class, event -> HCAutopsy.stop());
        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerLoggedInEvent.class, event -> {
            if (event.getEntity() instanceof ServerPlayer player) {
                HCAutopsy.join(player);
            }
        });
    }
}
