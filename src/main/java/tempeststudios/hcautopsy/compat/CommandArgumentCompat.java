package tempeststudios.hcautopsy.compat;

import com.mojang.brigadier.arguments.ArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;

/**
 * Minecraft 26.4 validates that arguments have native network-serializable
 * descriptors. Older builds use Brigadier's equivalent raw argument types.
 */
public final class CommandArgumentCompat {
    private CommandArgumentCompat() {
    }

    public static ArgumentType<String> word() {
        return stringArgument("word", StringArgumentType.word());
    }

    public static ArgumentType<String> greedyString() {
        return stringArgument("greedyString", StringArgumentType.greedyString());
    }

    @SuppressWarnings("unchecked")
    private static ArgumentType<String> stringArgument(String factory, ArgumentType<String> legacy) {
        try {
            Class<?> wrapper = Class.forName("net.minecraft.commands.arguments.StringArgument");
            return (ArgumentType<String>) wrapper.getMethod(factory).invoke(null);
        } catch (ClassNotFoundException ignored) {
            return legacy;
        } catch (ReflectiveOperationException | LinkageError | RuntimeException e) {
            throw new IllegalStateException("Could not create native command string argument " + factory, e);
        }
    }
}
