package tempeststudios.hcautopsy.smoke;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;

public final class FabricProbe implements ModInitializer {
    @Override
    public void onInitialize() {
        CommandRegistrationCallback.EVENT.register((dispatcher, context, environment) ->
                HCAutopsyServerSmokeTest.recordRegisteredCommands(dispatcher));
        ServerTickEvents.END_SERVER_TICK.register(HCAutopsyServerSmokeTest::tick);
    }
}
