#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SDKProceduralMeshActor.generated.h"

class UMaterialInterface;
class UProceduralMeshComponent;

UENUM(BlueprintType)
enum class ESDKProceduralShape : uint8
{
	BeveledPanel,
	IBeam,
	FlangedPipe,
	GratedDeck,
	LouveredVent,
	StaircaseRun
};

UCLASS(Blueprintable, BlueprintType)
class SDKVISUALCORE_API ASDKProceduralMeshActor : public AActor
{
	GENERATED_BODY()

public:
	ASDKProceduralMeshActor();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UProceduralMeshComponent> ProceduralMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Geometry")
	ESDKProceduralShape ShapeType = ESDKProceduralShape::BeveledPanel;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Geometry")
	FVector Dimensions = FVector(200.0f, 200.0f, 40.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Geometry", meta = (ClampMin = "0.5"))
	float BevelSize = 3.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Geometry", meta = (ClampMin = "0.001"))
	float WorldUVScale = 0.005f; // 1.0 UV per 200 cm

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Geometry", meta = (ClampMin = "3"))
	int32 RadialSegments = 18;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Geometry", meta = (ClampMin = "2"))
	int32 DetailCount = 8;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Geometry")
	TObjectPtr<UMaterialInterface> PrimaryMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Geometry")
	TObjectPtr<UMaterialInterface> SecondaryMaterial;

	UFUNCTION(BlueprintCallable, Category = "SDK|Geometry")
	void RebuildGeometry();

protected:
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

private:
	struct FMeshSectionBuild
	{
		TArray<FVector> Verts;
		TArray<int32> Tris;
		TArray<FVector> Normals;
		TArray<FVector2D> UVs;
	};

	void AppendBeveledBox(FMeshSectionBuild& Out, FVector Center, FVector Size, float Bevel) const;
	void AppendCylinder(FMeshSectionBuild& Out, FVector Start, FVector End, float Radius, int32 Segs) const;
	void CommitSection(int32 Index, FMeshSectionBuild& Data, UMaterialInterface* Mat);
};
