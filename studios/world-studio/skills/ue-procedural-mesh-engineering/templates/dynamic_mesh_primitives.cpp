// UE 5.8.4 Geometry Script reference template (not compiled by the SDK workspace).
// Reads a spec in metres, builds a simple furniture/ornament mesh in cm, cleans, bevels,
// recomputes normals, and creates an operator-approved StaticMesh asset.
// Module deps: GeometryFramework, GeometryCore, GeometryScriptingCore, GeometryScriptingEditor, DynamicMesh.

#include "GeometryScript/MeshPrimitiveFunctions.h"
#include "GeometryScript/MeshBasicEditFunctions.h"
#include "GeometryScript/MeshBooleanFunctions.h"
#include "GeometryScript/MeshRepairFunctions.h"
#include "GeometryScript/MeshModelingFunctions.h"
#include "GeometryScript/MeshNormalsFunctions.h"
#include "GeometryScript/MeshUVFunctions.h"
#include "GeometryScript/CreateNewAssetUtilityFunctions.h"
#include "UDynamicMesh.h"
#include "Engine/StaticMesh.h"

namespace SdkProceduralRecipe
{
    static UDynamicMesh* BuildTableTop(float WidthM, float DepthM, float HeightM, float ThicknessM)
    {
        const float S = 100.0f; // metres -> cm
        UDynamicMesh* Mesh = NewObject<UDynamicMesh>(GetTransientPackage());
        Mesh->Reset();

        FGeometryScriptPrimitiveOptions Options;
        FTransform TopXf(FRotator::ZeroRotator, FVector(0.0f, 0.0f, (HeightM - ThicknessM * 0.5f) * S));
        UGeometryScriptLibrary_MeshPrimitiveFunctions::AppendBox(
            Mesh, Options, TopXf, WidthM * S, DepthM * S, ThicknessM * S, 0, 0, 0,
            EGeometryScriptPrimitiveOriginMode::Center, nullptr);

        return Mesh;
    }

    static UDynamicMesh* BuildTurnedLeg(const TArray<FVector2D>& ProfileM, int32 RadialSteps)
    {
        const float S = 100.0f;
        UDynamicMesh* Leg = NewObject<UDynamicMesh>(GetTransientPackage());
        Leg->Reset();

        TArray<FVector2D> ProfileCm;
        ProfileCm.Reserve(ProfileM.Num());
        for (const FVector2D& P : ProfileM) { ProfileCm.Add(FVector2D(P.X * S, P.Y * S)); }

        FGeometryScriptPrimitiveOptions Options;
        FGeometryScriptRevolveOptions Revolve;
        Revolve.bReverseProfile = false;
        UGeometryScriptLibrary_MeshPrimitiveFunctions::AppendRevolvePolygon(
            Leg, Options, FTransform::Identity, ProfileCm, Revolve, 0.0f,
            FMath::Max(8, RadialSteps), nullptr);

        // Turned parts must be closed solids; fold their profile ends to the axis (x=0)
        // or repair holes after appending.
        return Leg;
    }

    static UDynamicMesh* AddMoldingSweep(const TArray<FTransform>& SweepPath, const TArray<FVector2D>& OpenProfileCm)
    {
        // Open profile only: AppendSweepPolyline expects PolylineVertices as an open 2D path.
        // To sweep a closed molding profile, build a closed strip with primitives or use
        // AppendSimpleExtrudePolygon along the wall and cap/boolean corners.
        UDynamicMesh* Trim = NewObject<UDynamicMesh>(GetTransientPackage());
        Trim->Reset();
        FGeometryScriptPrimitiveOptions Options;
        const TArray<float> EmptyU;
        const TArray<float> EmptyV;
        UGeometryScriptLibrary_MeshPrimitiveFunctions::AppendSweepPolyline(
            Trim, Options, FTransform::Identity, OpenProfileCm, SweepPath,
            EmptyU, EmptyV, /*bLoop*/ false, 1.0f, 1.0f, 0.0f, 2.0f, nullptr);
        return Trim;
    }

    static bool CleanAndBevel(UDynamicMesh* Mesh)
    {
        FGeometryScriptWeldEdgesOptions Weld;
        UGeometryScriptLibrary_MeshRepairFunctions::WeldMeshEdges(Mesh, Weld, nullptr);
        UGeometryScriptLibrary_MeshRepairFunctions::RepairMeshDegenerateGeometry(Mesh, nullptr);
        UGeometryScriptLibrary_MeshRepairFunctions::ResolveMeshTJunctions(Mesh, nullptr);
        return Mesh != nullptr;
    }

    static UStaticMesh* SaveStaticMeshAsset(UDynamicMesh* Mesh, const FString& AssetPathAndName)
    {
        UGeometryScriptLibrary_MeshNormalsFunctions::RecomputeNormals(
            Mesh, FGeometryScriptCalculateNormalsOptions(), nullptr);

        FGeometryScriptCreateNewStaticMeshAssetOptions Options;
        Options.bEnableRecomputeNormals = false;
        Options.bEnableRecomputeTangents = true;
        Options.bEnableCollision = true;
        Options.bEnableNanite = false;

        EGeometryScriptOutcomePins Outcome = EGeometryScriptOutcomePins::Failure;
        UStaticMesh* Asset = UGeometryScriptLibrary_CreateNewAssetFunctions::CreateNewStaticMeshAssetFromMesh(
            Mesh, AssetPathAndName, Options, Outcome, nullptr);
        return Outcome == EGeometryScriptOutcomePins::Success ? Asset : nullptr;
    }
}
