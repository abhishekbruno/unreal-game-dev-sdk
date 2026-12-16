#include "SDKVisualCore.h"

DEFINE_LOG_CATEGORY(LogSDKVisualCore);

void FSDKVisualCoreModule::StartupModule()
{
	UE_LOG(LogSDKVisualCore, Display, TEXT("SDKVisualCore V2.2 module loaded"));
}

void FSDKVisualCoreModule::ShutdownModule()
{
}

IMPLEMENT_MODULE(FSDKVisualCoreModule, SDKVisualCore)
