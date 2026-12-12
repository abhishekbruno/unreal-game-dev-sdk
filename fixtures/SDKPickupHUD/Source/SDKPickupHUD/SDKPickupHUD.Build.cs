using UnrealBuildTool;

public class SDKPickupHUD : ModuleRules
{
    public SDKPickupHUD(ReadOnlyTargetRules Target) : base(Target)
    {
        PrivateDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "UMG", "InputCore" });
    }
}
