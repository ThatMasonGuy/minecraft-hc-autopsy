package tempeststudios.hcautopsy.smoke.mixin;

import net.minecraft.server.MinecraftServer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import tempeststudios.hcautopsy.smoke.HCAutopsyServerSmokeTest;

// NeoForge moved its server tick event during the 1.20 series.
@Mixin(MinecraftServer.class)
public abstract class TickProbe {
    @Inject(method = "tickServer", at = @At("TAIL"))
    private void hcautopsy$observeServer(CallbackInfo ci) {
        HCAutopsyServerSmokeTest.tick((MinecraftServer) (Object) this);
    }
}
