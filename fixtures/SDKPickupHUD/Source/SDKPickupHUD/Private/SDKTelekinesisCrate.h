#pragma once

#include "Engine/StaticMeshActor.h"
#include "SDKTelekinesisCrate.generated.h"

UCLASS(Transient)
class ASDKTelekinesisCrate : public AStaticMeshActor
{
    GENERATED_BODY()

public:
    bool bTrackThrow = false;
    bool bHitWestWall = false;

    void NotifyHit(UPrimitiveComponent* MyComponent, AActor* Other,
        UPrimitiveComponent* OtherComponent, bool bSelfMoved, FVector HitLocation,
        FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit) override
    {
        Super::NotifyHit(MyComponent, Other, OtherComponent, bSelfMoved, HitLocation,
            HitNormal, NormalImpulse, Hit);
#if WITH_EDITOR
        if (bTrackThrow && Other && Other->GetActorLabel() == TEXT("Arena_Wall_West"))
        {
            bHitWestWall = true;
        }
#endif
    }
};
