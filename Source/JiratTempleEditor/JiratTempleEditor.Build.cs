using UnrealBuildTool;

/** Brings the meshes made in Blender into the project. Not part of the game. */
public class JiratTempleEditor : ModuleRules
{
	public JiratTempleEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "JiratTemple" });
		PrivateDependencyModuleNames.AddRange(new string[] { "UnrealEd", "MeshDescription", "StaticMeshDescription", "AssetRegistry", "Json", "PhysicsCore" });
	}
}
