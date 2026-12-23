#include "World/TempleScatter.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"

ATempleScatter::ATempleScatter()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

UHierarchicalInstancedStaticMeshComponent* ATempleScatter::AddLayer(UStaticMesh* Mesh, ETempleLayer Type, int32 Step, const TArray<FTransform>& Instances)
{
	const FName Name = MakeUniqueObjectName(this, UHierarchicalInstancedStaticMeshComponent::StaticClass(), *FString::Printf(TEXT("%s_%d"), *GetNameSafe(Mesh), Step));
	UHierarchicalInstancedStaticMeshComponent* C = NewObject<UHierarchicalInstancedStaticMeshComponent>(this, Name, RF_Transactional);
	C->SetMobility(EComponentMobility::Static);
	C->SetupAttachment(RootComponent);
	C->SetStaticMesh(Mesh);
	C->NumCustomDataFloats = 0;
	const bool bTree = Type == ETempleLayer::Tree;
	C->SetCollisionProfileName(bTree ? TEXT("BlockAll") : TEXT("NoCollision"));
	C->SetCastShadow(bTree || Type == ETempleLayer::Grass || Type == ETempleLayer::Plants);
	C->bCastDynamicShadow = C->CastShadow;
	C->bAffectDistanceFieldLighting = bTree;
	C->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid;
	C->SetWorldPositionOffsetDisableDistance(bTree ? 6000 : 2500);
	AddInstanceComponent(C);
	C->RegisterComponent();
	C->AddInstances(Instances, false, true, false);
	C->BuildTreeIfOutdated(false, true);
	FTempleLayer Layer;
	Layer.Type = Type;
	Layer.Step = Step;
	Layer.Component = C;
	ScatterLayers.Add(Layer);
	return C;
}

void ATempleScatter::ApplyQuality(int32 FoliageQuality, bool bWind, bool bMobile)
{
	const int32 Q = FMath::Clamp(FoliageQuality, 0, 4);
	//                              Low      Medium   High     Ultra    Cinematic
	const float Grass[] =         { 1300.f,  2200.f,  3600.f,  6000.f,  9000.f };
	const float Outer[] =         { 0.f,     3200.f,  5200.f,  8000.f,  12000.f };
	const float Leaves[] =        { 900.f,   1600.f,  2800.f,  5000.f,  8000.f };
	const float Pebbles[] =       { 0.f,     1000.f,  2000.f,  3500.f,  6000.f };
	const float Plants[] =        { 2600.f,  4000.f,  6500.f,  10000.f, 20000.f };
	const float Scale = bMobile ? 0.75f : 1.f;
	for (FTempleLayer& Layer : ScatterLayers)
	{
		UHierarchicalInstancedStaticMeshComponent* C = Layer.Component;
		if (!C)
		{
			continue;
		}
		C->SetEvaluateWorldPositionOffset(bWind);
		if (Layer.Type == ETempleLayer::Tree)
		{
			continue;
		}
		const float* Table = Layer.Type == ETempleLayer::Grass ? Grass : Layer.Type == ETempleLayer::OuterGrass ? Outer : Layer.Type == ETempleLayer::Leaves ? Leaves : Layer.Type == ETempleLayer::Plants ? Plants : Pebbles;
		const float End = Table[Q] * Scale;
		C->SetVisibility(End > 0.f && Layer.Step <= Q);
		C->SetCullDistances(FMath::RoundToInt(End * 0.75f), FMath::RoundToInt(End));
		C->SetCastShadow(!bMobile && ((Layer.Type == ETempleLayer::Grass && Q >= 3) || (Layer.Type == ETempleLayer::Plants && Q >= 2)));
	}
}
