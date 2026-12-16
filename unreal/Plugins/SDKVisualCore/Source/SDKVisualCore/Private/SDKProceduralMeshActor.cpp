#include "SDKProceduralMeshActor.h"
#include "KismetProceduralMeshLibrary.h"
#include "ProceduralMeshComponent.h"

ASDKProceduralMeshActor::ASDKProceduralMeshActor()
{
	PrimaryActorTick.bCanEverTick = false;

	ProceduralMesh = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("ProceduralMesh"));
	ProceduralMesh->bUseComplexAsSimpleCollision = true;
	ProceduralMesh->SetCollisionProfileName(TEXT("BlockAll"));
	ProceduralMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	SetRootComponent(ProceduralMesh);
}

void ASDKProceduralMeshActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	RebuildGeometry();
}

void ASDKProceduralMeshActor::BeginPlay()
{
	Super::BeginPlay();
	if (ProceduralMesh)
	{
		ProceduralMesh->bUseComplexAsSimpleCollision = true;
		ProceduralMesh->SetCollisionProfileName(TEXT("BlockAll"));
		ProceduralMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		RebuildGeometry();
	}
}

void ASDKProceduralMeshActor::AppendBeveledBox(FMeshSectionBuild& Out, FVector Center, FVector Size, float Bevel) const
{
	const FVector Half = Size * 0.5f;
	const float B = FMath::Clamp(Bevel, 0.25f, FMath::Min3(Half.X, Half.Y, Half.Z) * 0.35f);
	const FVector Inner = Half - FVector(B, B, B);

	auto AddQuad = [&](FVector A, FVector Bv, FVector C, FVector D, FVector Normal)
	{
		const int32 Base = Out.Verts.Num();
		Out.Verts.Add(Center + A);
		Out.Verts.Add(Center + Bv);
		Out.Verts.Add(Center + C);
		Out.Verts.Add(Center + D);

		const FVector AbsN = Normal.GetAbs();
		auto CalcUV = [&](FVector P) -> FVector2D
		{
			if (AbsN.Z >= AbsN.X && AbsN.Z >= AbsN.Y)
				return FVector2D(P.X * WorldUVScale, P.Y * WorldUVScale);
			if (AbsN.X >= AbsN.Y)
				return FVector2D(P.Y * WorldUVScale, P.Z * WorldUVScale);
			return FVector2D(P.X * WorldUVScale, P.Z * WorldUVScale);
		};

		for (int32 k = 0; k < 4; ++k)
		{
			Out.Normals.Add(Normal);
		}
		Out.UVs.Add(CalcUV(Center + A));
		Out.UVs.Add(CalcUV(Center + Bv));
		Out.UVs.Add(CalcUV(Center + C));
		Out.UVs.Add(CalcUV(Center + D));

		// Winding for UE front face
		Out.Tris.Add(Base + 0); Out.Tris.Add(Base + 1); Out.Tris.Add(Base + 2);
		Out.Tris.Add(Base + 0); Out.Tris.Add(Base + 2); Out.Tris.Add(Base + 3);
	};

	// 6 main inner faces
	AddQuad(FVector(-Inner.X, -Inner.Y,  Half.Z), FVector(-Inner.X,  Inner.Y,  Half.Z), FVector( Inner.X,  Inner.Y,  Half.Z), FVector( Inner.X, -Inner.Y,  Half.Z), FVector(0, 0, 1));
	AddQuad(FVector(-Inner.X,  Inner.Y, -Half.Z), FVector(-Inner.X, -Inner.Y, -Half.Z), FVector( Inner.X, -Inner.Y, -Half.Z), FVector( Inner.X,  Inner.Y, -Half.Z), FVector(0, 0, -1));
	AddQuad(FVector( Half.X, -Inner.Y, -Inner.Z), FVector( Half.X, -Inner.Y,  Inner.Z), FVector( Half.X,  Inner.Y,  Inner.Z), FVector( Half.X,  Inner.Y, -Inner.Z), FVector(1, 0, 0));
	AddQuad(FVector(-Half.X,  Inner.Y, -Inner.Z), FVector(-Half.X,  Inner.Y,  Inner.Z), FVector(-Half.X, -Inner.Y,  Inner.Z), FVector(-Half.X, -Inner.Y, -Inner.Z), FVector(-1, 0, 0));
	AddQuad(FVector( Inner.X,  Half.Y, -Inner.Z), FVector( Inner.X,  Half.Y,  Inner.Z), FVector(-Inner.X,  Half.Y,  Inner.Z), FVector(-Inner.X,  Half.Y, -Inner.Z), FVector(0, 1, 0));
	AddQuad(FVector(-Inner.X, -Half.Y, -Inner.Z), FVector(-Inner.X, -Half.Y,  Inner.Z), FVector( Inner.X, -Half.Y,  Inner.Z), FVector( Inner.X, -Half.Y, -Inner.Z), FVector(0, -1, 0));

	// 12 bevel chamfers
	const float InvSqrt2 = 0.70710678f;
	// Top 4 edges
	AddQuad(FVector( Inner.X, -Inner.Y,  Half.Z), FVector( Inner.X,  Inner.Y,  Half.Z), FVector( Half.X,  Inner.Y,  Inner.Z), FVector( Half.X, -Inner.Y,  Inner.Z), FVector(InvSqrt2, 0, InvSqrt2));
	AddQuad(FVector(-Inner.X,  Inner.Y,  Half.Z), FVector(-Inner.X, -Inner.Y,  Half.Z), FVector(-Half.X, -Inner.Y,  Inner.Z), FVector(-Half.X,  Inner.Y,  Inner.Z), FVector(-InvSqrt2, 0, InvSqrt2));
	AddQuad(FVector( Inner.X,  Inner.Y,  Half.Z), FVector(-Inner.X,  Inner.Y,  Half.Z), FVector(-Inner.X,  Half.Y,  Inner.Z), FVector( Inner.X,  Half.Y,  Inner.Z), FVector(0, InvSqrt2, InvSqrt2));
	AddQuad(FVector(-Inner.X, -Inner.Y,  Half.Z), FVector( Inner.X, -Inner.Y,  Half.Z), FVector( Inner.X, -Half.Y,  Inner.Z), FVector(-Inner.X, -Half.Y,  Inner.Z), FVector(0, -InvSqrt2, InvSqrt2));
	// Bottom 4 edges
	AddQuad(FVector( Half.X, -Inner.Y, -Inner.Z), FVector( Half.X,  Inner.Y, -Inner.Z), FVector( Inner.X,  Inner.Y, -Half.Z), FVector( Inner.X, -Inner.Y, -Half.Z), FVector(InvSqrt2, 0, -InvSqrt2));
	AddQuad(FVector(-Half.X,  Inner.Y, -Inner.Z), FVector(-Half.X, -Inner.Y, -Inner.Z), FVector(-Inner.X, -Inner.Y, -Half.Z), FVector(-Inner.X,  Inner.Y, -Half.Z), FVector(-InvSqrt2, 0, -InvSqrt2));
	AddQuad(FVector( Inner.X,  Half.Y, -Inner.Z), FVector(-Inner.X,  Half.Y, -Inner.Z), FVector(-Inner.X,  Inner.Y, -Half.Z), FVector( Inner.X,  Inner.Y, -Half.Z), FVector(0, InvSqrt2, -InvSqrt2));
	AddQuad(FVector(-Inner.X, -Half.Y, -Inner.Z), FVector( Inner.X, -Half.Y, -Inner.Z), FVector( Inner.X, -Inner.Y, -Half.Z), FVector(-Inner.X, -Inner.Y, -Half.Z), FVector(0, -InvSqrt2, -InvSqrt2));
	// Vertical 4 edges
	AddQuad(FVector( Half.X,  Inner.Y, -Inner.Z), FVector( Half.X,  Inner.Y,  Inner.Z), FVector( Inner.X,  Half.Y,  Inner.Z), FVector( Inner.X,  Half.Y, -Inner.Z), FVector(InvSqrt2, InvSqrt2, 0));
	AddQuad(FVector(-Inner.X,  Half.Y, -Inner.Z), FVector(-Inner.X,  Half.Y,  Inner.Z), FVector(-Half.X,  Inner.Y,  Inner.Z), FVector(-Half.X,  Inner.Y, -Inner.Z), FVector(-InvSqrt2, InvSqrt2, 0));
	AddQuad(FVector(-Half.X, -Inner.Y, -Inner.Z), FVector(-Half.X, -Inner.Y,  Inner.Z), FVector(-Inner.X, -Half.Y,  Inner.Z), FVector(-Inner.X, -Half.Y, -Inner.Z), FVector(-InvSqrt2, -InvSqrt2, 0));
	AddQuad(FVector( Inner.X, -Half.Y, -Inner.Z), FVector( Inner.X, -Half.Y,  Inner.Z), FVector( Half.X, -Inner.Y,  Inner.Z), FVector( Half.X, -Inner.Y, -Inner.Z), FVector(InvSqrt2, -InvSqrt2, 0));
}

void ASDKProceduralMeshActor::AppendCylinder(FMeshSectionBuild& Out, FVector Start, FVector End, float Radius, int32 Segs) const
{
	const FVector Axis = End - Start;
	const float Len = Axis.Size();
	if (Len < KINDA_SMALL_NUMBER)
	{
		return;
	}
	const FVector Dir = Axis / Len;
	const FVector Ref = FMath::Abs(Dir.Z) < 0.99f ? FVector::UpVector : FVector::ForwardVector;
	const FVector Right = FVector::CrossProduct(Ref, Dir).GetSafeNormal();
	const FVector Forward = FVector::CrossProduct(Dir, Right).GetSafeNormal();
	const int32 N = FMath::Max(6, Segs);

	const int32 Base = Out.Verts.Num();
	for (int32 i = 0; i <= N; ++i)
	{
		const float Angle = (static_cast<float>(i) / static_cast<float>(N)) * TWO_PI;
		const FVector Radial = Right * FMath::Cos(Angle) + Forward * FMath::Sin(Angle);
		const float U = (static_cast<float>(i) / static_cast<float>(N)) * TWO_PI * Radius * WorldUVScale;

		Out.Verts.Add(Start + Radial * Radius);
		Out.Normals.Add(Radial);
		Out.UVs.Add(FVector2D(U, 0.0f));

		Out.Verts.Add(End + Radial * Radius);
		Out.Normals.Add(Radial);
		Out.UVs.Add(FVector2D(U, Len * WorldUVScale));
	}
	for (int32 i = 0; i < N; ++i)
	{
		const int32 i0 = Base + i * 2;
		Out.Tris.Add(i0);     Out.Tris.Add(i0 + 1); Out.Tris.Add(i0 + 3);
		Out.Tris.Add(i0);     Out.Tris.Add(i0 + 3); Out.Tris.Add(i0 + 2);
	}

	// End caps
	auto AddCap = [&](FVector CapCenter, FVector CapNormal, bool bFlip)
	{
		const int32 CIdx = Out.Verts.Num();
		Out.Verts.Add(CapCenter);
		Out.Normals.Add(CapNormal);
		Out.UVs.Add(FVector2D(0.5f, 0.5f));
		for (int32 i = 0; i <= N; ++i)
		{
			const float Angle = (static_cast<float>(i) / static_cast<float>(N)) * TWO_PI;
			const FVector Radial = Right * FMath::Cos(Angle) + Forward * FMath::Sin(Angle);
			Out.Verts.Add(CapCenter + Radial * Radius);
			Out.Normals.Add(CapNormal);
			Out.UVs.Add(FVector2D(0.5f + FMath::Cos(Angle) * 0.5f, 0.5f + FMath::Sin(Angle) * 0.5f));
		}
		for (int32 i = 0; i < N; ++i)
		{
			if (bFlip)
			{
				Out.Tris.Add(CIdx); Out.Tris.Add(CIdx + 1 + i); Out.Tris.Add(CIdx + 2 + i);
			}
			else
			{
				Out.Tris.Add(CIdx); Out.Tris.Add(CIdx + 2 + i); Out.Tris.Add(CIdx + 1 + i);
			}
		}
	};
	AddCap(Start, -Dir, false);
	AddCap(End, Dir, true);
}

void ASDKProceduralMeshActor::CommitSection(int32 Index, FMeshSectionBuild& Data, UMaterialInterface* Mat)
{
	if (Data.Verts.IsEmpty())
	{
		return;
	}
	TArray<FLinearColor> Colors;
	Colors.Init(FLinearColor::White, Data.Verts.Num());
	TArray<FProcMeshTangent> Tangents;
	UKismetProceduralMeshLibrary::CalculateTangentsForMesh(Data.Verts, Data.Tris, Data.UVs, Data.Normals, Tangents);
	ProceduralMesh->CreateMeshSection_LinearColor(Index, Data.Verts, Data.Tris, Data.Normals, Data.UVs, Colors, Tangents, true);
	if (Mat)
	{
		ProceduralMesh->SetMaterial(Index, Mat);
	}
}

void ASDKProceduralMeshActor::RebuildGeometry()
{
	if (!ProceduralMesh)
	{
		return;
	}
	ProceduralMesh->ClearAllMeshSections();
	FMeshSectionBuild Main;
	FMeshSectionBuild Trim;

	const FVector Dim = Dimensions.ComponentMax(FVector(10.0f));
	switch (ShapeType)
	{
	case ESDKProceduralShape::BeveledPanel:
	{
		AppendBeveledBox(Main, FVector::ZeroVector, Dim, BevelSize);
		// Recessed center rib + corner bolt studs
		if (Dim.X >= 40.0f && Dim.Y >= 40.0f)
		{
			AppendBeveledBox(Trim, FVector(0, 0, Dim.Z * 0.5f + 1.5f), FVector(Dim.X * 0.86f, 6.0f, 3.0f), 1.0f);
			AppendBeveledBox(Trim, FVector(0, 0, -Dim.Z * 0.5f - 1.5f), FVector(Dim.X * 0.86f, 6.0f, 3.0f), 1.0f);
		}
		break;
	}
	case ESDKProceduralShape::IBeam:
	{
		const float FlangeH = FMath::Clamp(Dim.Z * 0.14f, 4.0f, 18.0f);
		const float WebThick = FMath::Clamp(Dim.Y * 0.24f, 4.0f, 16.0f);
		AppendBeveledBox(Main, FVector(0, 0,  Dim.Z * 0.5f - FlangeH * 0.5f), FVector(Dim.X, Dim.Y, FlangeH), BevelSize * 0.6f);
		AppendBeveledBox(Main, FVector(0, 0, -Dim.Z * 0.5f + FlangeH * 0.5f), FVector(Dim.X, Dim.Y, FlangeH), BevelSize * 0.6f);
		AppendBeveledBox(Main, FVector::ZeroVector, FVector(Dim.X, WebThick, Dim.Z - 2.0f * FlangeH), BevelSize * 0.5f);
		// Stiffener plates along beam
		const int32 Ribs = FMath::Max(2, DetailCount / 2);
		for (int32 i = 0; i < Ribs; ++i)
		{
			const float T = Ribs > 1 ? static_cast<float>(i) / static_cast<float>(Ribs - 1) - 0.5f : 0.0f;
			AppendBeveledBox(Trim, FVector(T * (Dim.X - 16.0f), 0, 0), FVector(4.0f, Dim.Y * 0.9f, Dim.Z - 2.0f * FlangeH), 0.75f);
		}
		break;
	}
	case ESDKProceduralShape::FlangedPipe:
	{
		const float Radius = FMath::Max(4.0f, Dim.Y * 0.5f);
		const float HalfLen = Dim.X * 0.5f;
		AppendCylinder(Main, FVector(-HalfLen, 0, 0), FVector(HalfLen, 0, 0), Radius, RadialSegments);
		const int32 Collars = FMath::Max(2, DetailCount / 2);
		for (int32 i = 0; i < Collars; ++i)
		{
			const float T = Collars > 1 ? static_cast<float>(i) / static_cast<float>(Collars - 1) - 0.5f : 0.0f;
			const float Cx = T * (Dim.X - 10.0f);
			AppendCylinder(Trim, FVector(Cx - 4.0f, 0, 0), FVector(Cx + 4.0f, 0, 0), Radius * 1.32f, RadialSegments);
		}
		break;
	}
	case ESDKProceduralShape::GratedDeck:
	{
		// Outer perimeter steel frame + cross-grating bars
		const float RailW = 8.0f;
		AppendBeveledBox(Main, FVector(0, -Dim.Y * 0.5f + RailW * 0.5f, 0), FVector(Dim.X, RailW, Dim.Z), 1.5f);
		AppendBeveledBox(Main, FVector(0,  Dim.Y * 0.5f - RailW * 0.5f, 0), FVector(Dim.X, RailW, Dim.Z), 1.5f);
		AppendBeveledBox(Main, FVector(-Dim.X * 0.5f + RailW * 0.5f, 0, 0), FVector(RailW, Dim.Y - 2.0f * RailW, Dim.Z), 1.5f);
		AppendBeveledBox(Main, FVector( Dim.X * 0.5f - RailW * 0.5f, 0, 0), FVector(RailW, Dim.Y - 2.0f * RailW, Dim.Z), 1.5f);
		const int32 Bars = FMath::Clamp(DetailCount, 3, 24);
		for (int32 i = 0; i < Bars; ++i)
		{
			const float T = static_cast<float>(i + 1) / static_cast<float>(Bars + 1) - 0.5f;
			AppendBeveledBox(Trim, FVector(T * (Dim.X - 2.0f * RailW), 0, 0), FVector(4.0f, Dim.Y - 2.0f * RailW, Dim.Z * 0.65f), 0.75f);
		}
		break;
	}
	case ESDKProceduralShape::LouveredVent:
	{
		const float FrameW = 8.0f;
		AppendBeveledBox(Main, FVector(0, -Dim.Y * 0.5f + FrameW * 0.5f, 0), FVector(Dim.X, FrameW, Dim.Z), 1.5f);
		AppendBeveledBox(Main, FVector(0,  Dim.Y * 0.5f - FrameW * 0.5f, 0), FVector(Dim.X, FrameW, Dim.Z), 1.5f);
		AppendBeveledBox(Main, FVector(0, 0,  Dim.Z * 0.5f - FrameW * 0.5f), FVector(Dim.X, Dim.Y - 2.0f * FrameW, FrameW), 1.5f);
		AppendBeveledBox(Main, FVector(0, 0, -Dim.Z * 0.5f + FrameW * 0.5f), FVector(Dim.X, Dim.Y - 2.0f * FrameW, FrameW), 1.5f);
		const int32 Slats = FMath::Clamp(DetailCount, 3, 16);
		for (int32 i = 0; i < Slats; ++i)
		{
			const float T = static_cast<float>(i + 1) / static_cast<float>(Slats + 1) - 0.5f;
			AppendBeveledBox(Trim, FVector(0, 0, T * (Dim.Z - 2.0f * FrameW)), FVector(Dim.X * 0.72f, Dim.Y - 2.0f * FrameW, 4.5f), 0.6f);
		}
		break;
	}
	case ESDKProceduralShape::StaircaseRun:
	{
		const int32 Steps = FMath::Clamp(DetailCount, 4, 24);
		const float StepDx = Dim.X / static_cast<float>(Steps);
		const float StepDz = Dim.Z / static_cast<float>(Steps);
		for (int32 i = 0; i < Steps; ++i)
		{
			const float Cx = -Dim.X * 0.5f + StepDx * (static_cast<float>(i) + 0.5f);
			const float Cz = -Dim.Z * 0.5f + StepDz * (static_cast<float>(i) + 0.5f);
			AppendBeveledBox(Main, FVector(Cx, 0, Cz), FVector(StepDx * 1.05f, Dim.Y - 12.0f, StepDz), 1.5f);
		}
		// Side stringers + handrails
		AppendBeveledBox(Trim, FVector(0, -Dim.Y * 0.5f + 3.0f, 0), FVector(Dim.X, 6.0f, 18.0f), 1.0f);
		AppendBeveledBox(Trim, FVector(0,  Dim.Y * 0.5f - 3.0f, 0), FVector(Dim.X, 6.0f, 18.0f), 1.0f);
		AppendCylinder(Trim, FVector(-Dim.X * 0.5f, -Dim.Y * 0.5f + 3.0f, -Dim.Z * 0.5f + 95.0f), FVector(Dim.X * 0.5f, -Dim.Y * 0.5f + 3.0f, Dim.Z * 0.5f + 95.0f), 2.5f, 10);
		AppendCylinder(Trim, FVector(-Dim.X * 0.5f,  Dim.Y * 0.5f - 3.0f, -Dim.Z * 0.5f + 95.0f), FVector(Dim.X * 0.5f,  Dim.Y * 0.5f - 3.0f, Dim.Z * 0.5f + 95.0f), 2.5f, 10);
		break;
	}
	}

	CommitSection(0, Main, PrimaryMaterial);
	if (!Trim.Verts.IsEmpty())
	{
		CommitSection(1, Trim, SecondaryMaterial ? SecondaryMaterial : PrimaryMaterial);
	}
}
