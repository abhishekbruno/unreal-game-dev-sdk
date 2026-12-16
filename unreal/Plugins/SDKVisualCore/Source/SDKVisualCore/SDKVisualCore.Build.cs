using UnrealBuildTool;

public class SDKVisualCore : ModuleRules
{
	public SDKVisualCore(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"UMG",
			"Slate",
			"SlateCore",
			"ProceduralMeshComponent",
			"Projects",
			"RenderCore",
			"RHI"
		});
	}
}
