using UnrealBuildTool;

/** Automatic checks of the game, started from the command line. Never part of a Shipping build. */
public class JiratTempleTests : ModuleRules
{
	public JiratTempleTests(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PrivateDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "RHI", "JiratTemple" });
	}
}
