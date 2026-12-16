using UnrealBuildTool;

public class IndustrialRealism : ModuleRules
{
	public IndustrialRealism(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"UMG",
			"Slate",
			"SlateCore",
			"ProceduralMeshComponent",
			"RenderCore",
			"RHI",
			"SDKVisualCore"
		});
	}
}
