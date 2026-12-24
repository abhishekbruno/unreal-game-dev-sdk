// Reference skeleton for UE 5.8.4 (not compiled by the SDK workspace).
// Imports geometry_architecture_generate output (metres), optionally appends
// trim boxes and bevelled trim, validates via Geometry Script, generates UVs
// and saves a native StaticMesh .uasset in an operator-approved project.

#include "GeometryScript/MeshBasicEditFunctions.h"
#include "GeometryScript/MeshModelingFunctions.h"
#include "GeometryScript/MeshNormalsFunctions.h"
#include "GeometryScript/MeshPrimitiveFunctions.h"
#include "GeometryScript/MeshUVFunctions.h"
#include "GeometryScript/CreateNewAssetUtilityFunctions.h"
#include "UDynamicMesh.h"

namespace SdkArchitectureHandoff
{
    struct FBuildingMeshMeters
    {
        TArray<FVector> Vertices;
        TArray<FIntVector> Triangles; // vertex indices, ccw outward
    };

    static UDynamicMesh* BuildDynamicMesh(const FBuildingMeshMeters& InMeters)
    {
        UDynamicMesh* Mesh = NewObject<UDynamicMesh>(GetTransientPackage());
        Mesh->Reset();

        FGeometryScriptSimpleMeshBuffers Buffers;
        Buffers.Vertices.Reserve(InMeters.Vertices.Num());
        for (const FVector& V : InMeters.Vertices)
        {
            Buffers.Vertices.Add(V * 100.0); // kernel metres -> Unreal cm
        }
        Buffers.Triangles = InMeters.Triangles;

        FGeometryScriptIndexList NewTriangleIndices;
        UGeometryScriptLibrary_MeshBasicEditFunctions::AppendBuffersToMesh(
            Mesh, Buffers, NewTriangleIndices, /*MaterialID*/ 0, /*bDeferChangeNotifications*/ false, nullptr);
        return Mesh;
    }

    static void AddSimpleTrimBands(UDynamicMesh* Mesh, float WallHeightCm, float OverhangCm)
    {
        // Example native detail: two thin cornice bands around the facade.
        // Real passes should derive positions from the building spec / bay grid.
        FGeometryScriptPrimitiveOptions Options;
        for (int32 Index = 0; Index < 2; ++Index)
        {
            const float ZCm = WallHeightCm * (0.5f + 0.5f * Index);
            UGeometryScriptLibrary_MeshPrimitiveFunctions::AppendBox(
                Mesh, Options, FTransform(FVector(0.0, 0.0, ZCm)),
                /*DimensionX*/ 1850.0f, /*DimensionY*/ 1250.0f, /*DimensionZ*/ 12.0f,
                0, 0, 0, EGeometryScriptPrimitiveOriginMode::Center, nullptr);
        }
        FGeometryScriptMeshBevelSelectionOptions BevelOptions;
        FGeometryScriptMeshSelection EmptySelection; // ALL selection if needed
        UGeometryScriptLibrary_MeshModelingFunctions::ApplyMeshBevelSelection(
            Mesh, EmptySelection, EGeometryScriptMeshBevelSelectionMode::TriangleArea, BevelOptions, nullptr);
    }

    static UStaticMesh* SaveBuildingAsset(
        UDynamicMesh* Mesh, const FString& AssetPathAndName)
    {
        UGeometryScriptLibrary_MeshNormalsFunctions::RecomputeNormals(
            Mesh, FGeometryScriptCalculateNormalsOptions(), nullptr);
        UGeometryScriptLibrary_MeshUVFunctions::SetMeshUVsFromBoxProjection(
            Mesh, /*UV Channel*/ 0, FTransform::Identity, FGeometryScriptMeshSelection(), 2, nullptr);

        FGeometryScriptCreateNewStaticMeshAssetOptions Options;
        Options.bEnableRecomputeNormals = false;
        Options.bEnableRecomputeTangents = true;
        Options.bEnableCollision = true;
        Options.bEnableNanite = false; // decide per asset class; profile first

        EGeometryScriptOutcomePins Outcome = EGeometryScriptOutcomePins::Failure;
        UStaticMesh* Asset = UGeometryScriptLibrary_CreateNewAssetFunctions::CreateNewStaticMeshAssetFromMesh(
            Mesh, AssetPathAndName, Options, Outcome, nullptr);
        return Outcome == EGeometryScriptOutcomePins::Success ? Asset : nullptr;
    }
}
