using UnrealBuildTool;

public class BlacksiteCore : ModuleRules
{
    public BlacksiteCore(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

        PublicDependencyModuleNames.AddRange(new[]
        {
            "Core",
            "CoreUObject",
            "Engine"
        });

        PrivateDependencyModuleNames.AddRange(new[]
        {
            "InputCore",
            "PhysicsCore",
            "Slate",
            "SlateCore",
            "UMG"
        });
    }
}
