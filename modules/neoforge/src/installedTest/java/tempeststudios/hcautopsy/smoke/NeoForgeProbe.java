package tempeststudios.hcautopsy.smoke;

import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

@Mod("hcautopsy_test")
public final class NeoForgeProbe {
    public NeoForgeProbe() {
        NeoForge.EVENT_BUS.addListener(RegisterCommandsEvent.class,
                event -> HCAutopsyServerSmokeTest.recordRegisteredCommands(event.getDispatcher()));
    }
}
