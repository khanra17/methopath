#include "TempleImport.h"
#include "World/TempleScatter.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Editor.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "Misc/FileHelper.h"
#include "PhysicsEngine/BodySetup.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "StaticMeshAttributes.h"
#include "StaticMeshResources.h"
#include "UObject/Package.h"

namespace
{
	struct FReader
	{
		const uint8* Data;
		int64 Left;
		template <typename T> const T* Take(int64 Count)
		{
			const int64 Bytes = Count * sizeof(T);
			check(Bytes <= Left);
			const T* Result = reinterpret_cast<const T*>(Data);
			Data += Bytes;
			Left -= Bytes;
			return Result;
		}
	};

	void ReadMesh(FReader& In, int32 NumVerts, int32 NumTris, const TArray<FName>& Slots, FMeshDescription& Out, TArray<int32>* OutSectionSlots = nullptr)
	{
		const FVector3f* P = In.Take<FVector3f>(NumVerts);
		const FVector3f* N = In.Take<FVector3f>(NumVerts);
		const FVector2f* UV0 = In.Take<FVector2f>(NumVerts);
		const FVector2f* UV1 = In.Take<FVector2f>(NumVerts);
		const uint8* C = In.Take<uint8>(NumVerts * 4);
		const int32* I = In.Take<int32>(int64(NumTris) * 3);
		const int32* M = In.Take<int32>(NumTris);

		FStaticMeshAttributes A(Out);
		A.Register();
		A.GetVertexInstanceUVs().SetNumChannels(2);
		Out.ReserveNewVertices(NumVerts);
		Out.ReserveNewVertexInstances(NumVerts);
		Out.ReserveNewTriangles(NumTris);
		Out.ReserveNewEdges(NumTris * 2);
		TVertexAttributesRef<FVector3f> Positions = A.GetVertexPositions();
		TVertexInstanceAttributesRef<FVector3f> Normals = A.GetVertexInstanceNormals();
		TVertexInstanceAttributesRef<FVector2f> UVs = A.GetVertexInstanceUVs();
		TVertexInstanceAttributesRef<FVector4f> Colors = A.GetVertexInstanceColors();
		TPolygonGroupAttributesRef<FName> GroupNames = A.GetPolygonGroupMaterialSlotNames();

		TArray<FVertexInstanceID> Corner;
		Corner.SetNumUninitialized(NumVerts);
		for (int32 v = 0; v < NumVerts; ++v)
		{
			const FVertexID Vertex = Out.CreateVertex();
			Positions[Vertex] = P[v];
			const FVertexInstanceID Instance = Out.CreateVertexInstance(Vertex);
			Normals[Instance] = N[v].GetSafeNormal(UE_SMALL_NUMBER, FVector3f::UpVector);
			UVs.Set(Instance, 0, UV0[v]);
			UVs.Set(Instance, 1, UV1[v]);
			// the mesh builder converts linear to sRGB bytes, so undo that here and keep the exported bytes
			Colors[Instance] = FVector4f(FLinearColor(FColor(C[v * 4], C[v * 4 + 1], C[v * 4 + 2], C[v * 4 + 3])));
			Corner[v] = Instance;
		}
		TMap<int32, FPolygonGroupID> Groups;
		for (int32 t = 0; t < NumTris; ++t)
		{
			FPolygonGroupID* Group = Groups.Find(M[t]);
			if (!Group)
			{
				const FPolygonGroupID New = Out.CreatePolygonGroup();
				GroupNames[New] = Slots[M[t]];
				Group = &Groups.Add(M[t], New);
				if (OutSectionSlots)
				{
					OutSectionSlots->Add(M[t]);
				}
			}
			const FVertexInstanceID Tri[3] = { Corner[I[t * 3]], Corner[I[t * 3 + 1]], Corner[I[t * 3 + 2]] };
			if (Tri[0] != Tri[1] && Tri[1] != Tri[2] && Tri[0] != Tri[2])
			{
				Out.CreateTriangle(*Group, MakeArrayView(Tri, 3));
			}
		}
	}
}

UStaticMesh* UTempleImportLibrary::ImportMesh(const FString& File, const FString& PackagePath, const TMap<FName, UMaterialInterface*>& Materials)
{
	TArray64<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *File) || Bytes.Num() < 8 || FMemory::Memcmp(Bytes.GetData(), "JTM1", 4) != 0)
	{
		UE_LOG(LogTemp, Error, TEXT("Temple import: cannot read %s"), *File);
		return nullptr;
	}
	FReader In{ Bytes.GetData() + 4, Bytes.Num() - 4 };
	const uint32 JsonLength = *In.Take<uint32>(1);
	const FString Text = FString::ConstructFromPtrSize(reinterpret_cast<const ANSICHAR*>(In.Take<uint8>(JsonLength)), JsonLength);
	TSharedPtr<FJsonObject> Head;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Head) || !Head.IsValid())
	{
		UE_LOG(LogTemp, Error, TEXT("Temple import: bad header in %s"), *File);
		return nullptr;
	}

	TArray<FName> Slots;
	for (const TSharedPtr<FJsonValue>& Value : Head->GetArrayField(TEXT("slots")))
	{
		Slots.Add(FName(*Value->AsString()));
	}
	auto Numbers = [&](const TCHAR* Key)
	{
		TArray<double> Result;
		const TArray<TSharedPtr<FJsonValue>>* Array = nullptr;
		if (Head->TryGetArrayField(Key, Array))
		{
			for (const TSharedPtr<FJsonValue>& Value : *Array)
			{
				Result.Add(Value->AsNumber());
			}
		}
		return Result;
	};
	const TArray<double> Screens = Numbers(TEXT("screens"));
	const TArray<double> Reduce = Numbers(TEXT("reduce"));
	const TArray<double> Hires = Numbers(TEXT("hires"));
	const TSharedPtr<FJsonObject> Nanite = Head->GetObjectField(TEXT("nanite"));
	bool bFoliage = false, bNanite = false;
	Nanite->TryGetBoolField(TEXT("foliage"), bFoliage);
	Nanite->TryGetBoolField(TEXT("on"), bNanite);
	bNanite |= bFoliage;

	UPackage* Package = CreatePackage(*PackagePath);
	Package->FullyLoad();
	const FName AssetName = *FPackageName::GetShortName(PackagePath);
	UStaticMesh* Mesh = FindObject<UStaticMesh>(Package, *AssetName.ToString());
	const bool bNew = Mesh == nullptr;
	if (bNew)
	{
		Mesh = NewObject<UStaticMesh>(Package, AssetName, RF_Public | RF_Standalone);
	}
	else
	{
		Mesh->PreEditChange(nullptr);
		Mesh->ClearHiResMeshDescription();
	}
	Mesh->SetNumSourceModels(0);
	Mesh->GetSectionInfoMap().Clear();
	Mesh->GetOriginalSectionInfoMap().Clear();

	TArray<FStaticMaterial> StaticMaterials;
	for (const FName& Slot : Slots)
	{
		UMaterialInterface* const* Found = Materials.Find(Slot);
		if (!Found || !*Found)
		{
			UE_LOG(LogTemp, Warning, TEXT("Temple import: %s has no material for slot %s"), *AssetName.ToString(), *Slot.ToString());
		}
		StaticMaterials.Add(FStaticMaterial(Found ? *Found : nullptr, Slot, Slot));
	}
	Mesh->SetStaticMaterials(StaticMaterials);

	const TArray<TSharedPtr<FJsonValue>>& Lods = Head->GetArrayField(TEXT("lods"));
	const int32 NumAuthored = Lods.Num();
	const int32 NumLods = NumAuthored + (NumAuthored == 1 ? Reduce.Num() : 0);
	for (int32 L = 0; L < NumLods; ++L)
	{
		FStaticMeshSourceModel& Model = Mesh->AddSourceModel();
		FMeshBuildSettings& Build = Model.BuildSettings;
		Build.bRecomputeNormals = false;
		Build.bRecomputeTangents = true;
		Build.bUseMikkTSpace = true;
		Build.bRemoveDegenerates = true;
		Build.bGenerateLightmapUVs = false;
		Build.bUseHighPrecisionTangentBasis = false;
		Build.bUseFullPrecisionUVs = !bFoliage;
		Build.bGenerateDistanceFieldAsIfTwoSided = bFoliage;
		Build.DistanceFieldResolutionScale = bFoliage ? 0.6f : 1.f;
		Model.ScreenSize = Screens.IsValidIndex(L) ? float(Screens[L]) : FMath::Pow(0.4f, float(L));
		if (L < NumAuthored)
		{
			FMeshDescription* Description = Mesh->CreateMeshDescription(L);
			const TArray<TSharedPtr<FJsonValue>>& Size = Lods[L]->AsArray();
			TArray<int32> SectionSlots;
			ReadMesh(In, int32(Size[0]->AsNumber()), int32(Size[1]->AsNumber()), Slots, *Description, &SectionSlots);
			Mesh->CommitMeshDescription(L);
			// Sections are numbered in the order they appear in the file, so record which slot each one uses.
			for (int32 Section = 0; Section < SectionSlots.Num(); ++Section)
			{
				Mesh->GetSectionInfoMap().Set(L, Section, FMeshSectionInfo(SectionSlots[Section]));
			}
			Model.ReductionSettings.PercentTriangles = 1.f;
			Model.ReductionSettings.MaxDeviation = 0.f;
		}
		else
		{
			Model.ReductionSettings.BaseLODModel = 0;
			Model.ReductionSettings.PercentTriangles = float(Reduce[L - NumAuthored]);
			Model.ReductionSettings.PercentVertices = float(Reduce[L - NumAuthored]);
		}
	}
	Mesh->GetOriginalSectionInfoMap().CopyFrom(Mesh->GetSectionInfoMap());
	if (Hires.Num() == 2)
	{
		FMeshDescription* Description = Mesh->CreateHiResMeshDescription();
		ReadMesh(In, int32(Hires[0]), int32(Hires[1]), Slots, *Description);
		Mesh->GetHiResSourceModel().BuildSettings = Mesh->GetSourceModel(0).BuildSettings;
		Mesh->CommitHiResMeshDescription();
	}

	FMeshNaniteSettings Settings = Mesh->GetNaniteSettings();
	Settings.bEnabled = bNanite;
	Settings.FallbackTarget = ENaniteFallbackTarget::PercentTriangles;
	Settings.FallbackPercentTriangles = 1.f;
	Settings.FallbackRelativeError = 0.f;
	Settings.GenerateFallback = ENaniteGenerateFallback::Enabled;
	Settings.ShapePreservation = bFoliage ? ENaniteShapePreservation::PreserveArea : ENaniteShapePreservation::None;
	Mesh->SetNaniteSettings(Settings);
	Mesh->SetAutoComputeLODScreenSize(false);
	Mesh->bAllowCPUAccess = false;
	Mesh->SetLightMapCoordinateIndex(1);
	Mesh->SetImportVersion(EImportStaticMeshVersion::LastVersion);

	Mesh->CreateBodySetup();
	UBodySetup* Body = Mesh->GetBodySetup();
	Body->RemoveSimpleCollision();
	FString Collision;
	Head->TryGetStringField(TEXT("collision"), Collision);
	Body->CollisionTraceFlag = Collision == TEXT("complex") ? CTF_UseComplexAsSimple : CTF_UseSimpleAsComplex;
	Body->DefaultInstance.SetCollisionProfileName(Collision == TEXT("none") ? TEXT("NoCollision") : TEXT("BlockAll"));
	// people walk on these, so use the exact shape; only the heaviest meshes use their first reduced shape
	const FMeshDescription* Base = Mesh->GetMeshDescription(0);
	const bool bHeavy = Base && Base->Triangles().Num() > 60000;
	Mesh->LODForCollision = Collision == TEXT("complex") && bHeavy ? FMath::Min(1, NumLods - 1) : 0;
	const TArray<TSharedPtr<FJsonValue>>* Capsules = nullptr;
	if (Head->TryGetArrayField(TEXT("capsules"), Capsules))
	{
		for (const TSharedPtr<FJsonValue>& Value : *Capsules)
		{
			const TArray<TSharedPtr<FJsonValue>>& C = Value->AsArray();
			FKSphylElem Capsule(float(C[3]->AsNumber()), float(C[4]->AsNumber()));
			Capsule.Center = FVector(C[0]->AsNumber(), C[1]->AsNumber(), C[2]->AsNumber());
			Body->AggGeom.SphylElems.Add(Capsule);
		}
		if (Capsules->Num())
		{
			Body->DefaultInstance.SetCollisionProfileName(TEXT("BlockAll"));
		}
	}

	Mesh->Build(true);
	if (Collision == TEXT("box"))
	{
		const FBox Bounds = Mesh->GetBoundingBox();
		const FVector Size = Bounds.GetSize();
		FKBoxElem Box(Size.X * 0.96f, Size.Y * 0.7f, Size.Z);
		Box.Center = Bounds.GetCenter();
		Body->AggGeom.BoxElems.Add(Box);
	}
	Body->InvalidatePhysicsData();
	Body->CreatePhysicsMeshes();
	Mesh->PostEditChange();
	Mesh->MarkPackageDirty();
	if (bNew)
	{
		FAssetRegistryModule::AssetCreated(Mesh);
	}
	return Mesh;
}

int32 UTempleImportLibrary::AddScatterLayer(ATempleScatter* Actor, UStaticMesh* Mesh, int32 Layer, int32 Step, const FString& File)
{
	TArray<uint8> Bytes;
	if (!Actor || !Mesh || !FFileHelper::LoadFileToArray(Bytes, *File))
	{
		return -1;
	}
	const int32 Count = Bytes.Num() / (10 * sizeof(float));
	const float* F = reinterpret_cast<const float*>(Bytes.GetData());
	TArray<FTransform> Instances;
	Instances.Reserve(Count);
	for (int32 i = 0; i < Count; ++i, F += 10)
	{
		Instances.Add(FTransform(FQuat(F[3], F[4], F[5], F[6]).GetNormalized(), FVector(F[0], F[1], F[2]), FVector(F[7], F[8], F[9])));
	}
	Actor->Modify();
	Actor->AddLayer(Mesh, static_cast<ETempleLayer>(FMath::Clamp(Layer, 0, 5)), Step, Instances);
	Actor->MarkPackageDirty();
	return Count;
}

AActor* UTempleImportLibrary::SpawnInLevel(TSubclassOf<AActor> ActorClass, const FTransform& Transform)
{
	UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
	return World && ActorClass ? GEditor->AddActor(World->GetCurrentLevel(), ActorClass, Transform, true, RF_Transactional, false) : nullptr;
}
