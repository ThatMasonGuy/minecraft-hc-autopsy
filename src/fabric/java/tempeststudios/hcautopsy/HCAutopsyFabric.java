package tempeststudios.hcautopsy;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.loader.api.FabricLoader;

public final class HCAutopsyFabric implements ModInitializer {
    @Override
    public void onInitialize() {
        HCAutopsy.initialize(FabricLoader.getInstance().getConfigDir());
        CommandRegistrationCallback.EVENT.register((dispatcher, context, environment) ->
                HCAutopsy.registerCommands(dispatcher));
        ServerLifecycleEvents.SERVER_STARTED.register(HCAutopsy::start);
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> HCAutopsy.stop());
        ServerPlayConnectionEvents.JOIN.register((handler, sender, server) ->
                HCAutopsy.join(handler.getPlayer()));
    }
}
