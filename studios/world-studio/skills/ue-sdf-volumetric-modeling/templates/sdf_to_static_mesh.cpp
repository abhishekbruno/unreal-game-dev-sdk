// Reference skeleton for UE 5.8.4 (not compiled by the SDK workspace).
// Takes the triangle mesh returned by geometry_sdf_mesh (metres), converts to cm,
// optionally applies native voxel polish, computes normals/UVs and saves a StaticMesh.

#include "GeometryScript/MeshBasicEditFunctions.h"
#include "GeometryScript/MeshNormalsFunctions.h"
#include "GeometryScript/MeshUVFunctions.h"
#include "GeometryScript/MeshVoxelFunctions.h"
#include "GeometryScript/CreateNewAssetUtilityFunctions.h"
#include "UDynamicMesh.h"

namespace SdkSdfHandoff
{
    struct FSdfTriangleMesh
    {
        TArray<FVector> VerticesMeters;
        TArray<FIntVector> Triangles;
    };

    static UStaticMesh* CreateAssetFromSdfMesh(
        const FSdfTriangleMesh& SourceMeters,
        const FString& AssetPathAndName,
        bool bApplyVoxelPolish)
    {
        UDynamicMesh* Mesh = NewObject<UDynamicMesh>(GetTransientPackage());
        Mesh->Reset();

        FGeometryScriptSimpleMeshBuffers Buffers;
        Buffers.Vertices.Reserve(SourceMeters.VerticesMeters.Num());
        for (const FVector& P : SourceMeters.VerticesMeters)
        {
            Buffers.Vertices.Add(P * 100.0); // metres -> cm
        }
        Buffers.Triangles = SourceMeters.Triangles;
        FGeometryScriptIndexList NewTriangleIndices;
        UGeometryScriptLibrary_MeshBasicEditFunctions::AppendBuffersToMesh(
            Mesh, Buffers, NewTriangleIndices, 0, false, nullptr);

        if (bApplyVoxelPolish)
        {
            FGeometryScriptMorphologyOptions Morphology;
            Morphology.Operation = EGeometryScriptMorphologicalOpType::Dilate;
            Morphology.Distance = 0.5f; // cm; keep tiny or skip for crisp surfaces
            UGeometryScriptLibrary_MeshVoxelFunctions::ApplyMeshMorphology(Mesh, Morphology, nullptr);
        }

        UGeometryScriptLibrary_MeshNormalsFunctions::RecomputeNormals(
            Mesh, FGeometryScriptCalculateNormalsOptions(), nullptr);
        UGeometryScriptLibrary_MeshUVFunctions::AutoGenerateXAtlasMeshUVs(
            Mesh, 0, FGeometryScriptXAtlasOptions(), nullptr);

        FGeometryScriptCreateNewStaticMeshAssetOptions Options;
        Options.bEnableRecomputeNormals = false;
        Options.bEnableRecomputeTangents = true;
        Options.bEnableCollision = true;
        Options.bEnableNanite = false;

        EGeometryScriptOutcomePins Outcome = EGeometryScriptOutcomePins::Failure;
        UStaticMesh* Result = UGeometryScriptLibrary_CreateNewAssetFunctions::CreateNewStaticMeshAssetFromMesh(
            Mesh, AssetPathAndName, Options, Outcome, nullptr);
        return Outcome == EGeometryScriptOutcomePins::Success ? Result : nullptr;
    }
}
