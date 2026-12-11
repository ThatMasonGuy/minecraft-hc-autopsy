package tempeststudios.hcautopsy.compat;

import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.mojang.brigadier.suggestion.Suggestions;
import com.mojang.brigadier.suggestion.SuggestionsBuilder;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.server.MinecraftServer;

import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Proxy;
import java.util.concurrent.CompletableFuture;
import java.util.function.BiFunction;

/**
 * Wrap server-generated completions in the native 26.4 descriptor so the
 * client receives an ask-server suggestion rather than an unsupported lambda.
 * Retains ordinary Brigadier providers on legacy runtimes.
 */
public final class CommandSuggestionCompat {
    private CommandSuggestionCompat() {
    }

    @SuppressWarnings("unchecked")
    public static SuggestionProvider<CommandSourceStack> serverOnly(
            BiFunction<MinecraftServer, SuggestionsBuilder, CompletableFuture<Suggestions>> generate
    ) {
        try {
            Class<?> serverOnlyType = Class.forName("net.minecraft.commands.suggestions.ServerOnlyCustomSuggestion");
            Class<?> providers = Class.forName("net.minecraft.commands.suggestions.SuggestionProviders");
            Object suggestion = Proxy.newProxyInstance(
                    serverOnlyType.getClassLoader(), new Class<?>[]{serverOnlyType},
                    (proxy, method, args) -> {
                        if (method.isDefault()) {
                            return InvocationHandler.invokeDefault(proxy, method, args);
                        }
                        if (method.getName().equals("generate") && args != null && args.length == 3) {
                            return generate.apply((MinecraftServer) args[0], (SuggestionsBuilder) args[2]);
                        }
                        return switch (method.getName()) {
                            case "toString" -> "HC Autopsy server-only suggestion";
                            case "hashCode" -> System.identityHashCode(proxy);
                            case "equals" -> proxy == args[0];
                            default -> throw new UnsupportedOperationException(method.toString());
                        };
                    });
            return (SuggestionProvider<CommandSourceStack>) providers.getMethod("serverOnly", serverOnlyType)
                    .invoke(null, suggestion);
        } catch (ClassNotFoundException ignored) {
            return (ctx, builder) -> generate.apply(ctx.getSource().getServer(), builder);
        } catch (ReflectiveOperationException | LinkageError | RuntimeException e) {
            throw new IllegalStateException("Could not wrap native server-only command suggestion", e);
        }
    }
}
