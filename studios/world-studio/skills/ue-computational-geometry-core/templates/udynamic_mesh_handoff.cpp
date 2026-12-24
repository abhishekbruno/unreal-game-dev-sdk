// Geometry Script handoff template for UE 5.8.4 (reference snippet, not compiled by the SDK workspace).
// Module dependencies: GeometryFramework, GeometryCore, GeometryScriptingCore, GeometryScriptingEditor, DynamicMesh.
// Input: `geometry_mesh_optimize` (or `geometry_mesh_inspect`) MCP report JSON saved as MeshReport.json.
// Output: native StaticMesh asset under /Game/SDK/Geometry/. Requires operator approval and an SDK-owned project.

#include "GeometryScript/MeshBasicEditFunctions.h"
#include "GeometryScript/MeshNormalsFunctions.h"
#include "GeometryScript/MeshRepairFunctions.h"
#include "GeometryScript/MeshUVFunctions.h"
#include "GeometryScript/CreateNewAssetUtilityFunctions.h"
#include "GeometryScript/MeshSimplifyFunctions.h"
#include "UDynamicMesh.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"

namespace SdkGeometryHandoff
{
    static bool LoadReportMesh(const FString& JsonFile, TArray<FVector>& OutVertsCm, TArray<FIntVector>& OutTris)
    {
        FString Raw;
        if (!FFileHelper::LoadFileToString(Raw, *JsonFile)) { return false; }

        TSharedPtr<FJsonObject> Root;
        const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
        if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid()) { return false; }

        const TSharedPtr<FJsonObject> Mesh = Root->GetObjectField(TEXT("mesh"));
        if (!Mesh.IsValid()) { return false; }

        for (const TSharedPtr<FJsonValue>& V : Mesh->GetArrayField(TEXT("vertices")))
        {
            const TArray<TSharedPtr<FJsonValue>>& A = V->AsArray();
            // Kernel is in metres; Unreal is in centimetres.
            OutVertsCm.Add(FVector(A[0]->AsNumber() * 100.0, A[1]->AsNumber() * 100.0, A[2]->AsNumber() * 100.0));
        }
        for (const TSharedPtr<FJsonValue>& T : Mesh->GetArrayField(TEXT("triangles")))
        {
            const TArray<TSharedPtr<FJsonValue>>& A = T->AsArray();
            OutTris.Add(FIntVector(
                static_cast<int32>(A[0]->AsNumber()),
                static_cast<int32>(A[1]->AsNumber()),
                static_cast<int32>(A[2]->AsNumber())));
        }
        return OutVertsCm.Num() > 0 && OutTris.Num() > 0;
    }

    static UStaticMesh* CreateStaticMeshAsset(const FString& JsonFile, const FString& AssetPathAndName)
    {
        TArray<FVector> VertsCm;
        TArray<FIntVector> Tris;
        if (!LoadReportMesh(JsonFile, VertsCm, Tris)) { return nullptr; }

        UDynamicMesh* TargetMesh = NewObject<UDynamicMesh>(GetTransientPackage());
        TargetMesh->Reset();

        FGeometryScriptSimpleMeshBuffers Buffers;
        Buffers.Vertices = MoveTemp(VertsCm);
        Buffers.Triangles = MoveTemp(Tris);

        FGeometryScriptIndexList NewTriangleIndices;
        UGeometryScriptLibrary_MeshBasicEditFunctions::AppendBuffersToMesh(
            TargetMesh, Buffers, NewTriangleIndices, /*MaterialID*/ 0, /*bDeferChangeNotifications*/ false, nullptr);

        // Weld/clean before creating the asset if the kernel reported cracks or near-duplicate seams.
        FGeometryScriptWeldEdgesOptions WeldOptions;
        UGeometryScriptLibrary_MeshRepairFunctions::WeldMeshEdges(TargetMesh, WeldOptions, nullptr);

        // Surface normals (and tangents via the asset options below).
        UGeometryScriptLibrary_MeshNormalsFunctions::RecomputeNormals(TargetMesh, FGeometryScriptCalculateNormalsOptions(), nullptr);

        // Optional UV generation when the kernel mesh has no UV0:
        // UGeometryScriptLibrary_MeshUVFunctions::AutoGenerateXAtlasMeshUVs(TargetMesh, 0, FGeometryScriptXAtlasOptions(), nullptr);

        FGeometryScriptCreateNewStaticMeshAssetOptions Options;
        Options.bEnableRecomputeNormals = false;   // already recomputed above
        Options.bEnableRecomputeTangents = true;
        Options.bEnableCollision = true;
        Options.bEnableNanite = false;             // enable per asset budget after profiling

        EGeometryScriptOutcomePins Outcome = EGeometryScriptOutcomePins::Failure;
        UStaticMesh* Asset = UGeometryScriptLibrary_CreateNewAssetFunctions::CreateNewStaticMeshAssetFromMesh(
            TargetMesh, AssetPathAndName, Options, Outcome, nullptr);
        return Outcome == EGeometryScriptOutcomePins::Success ? Asset : nullptr;
    }
}
