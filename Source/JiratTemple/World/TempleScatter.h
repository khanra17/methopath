#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TempleScatter.generated.h"

class UHierarchicalInstancedStaticMeshComponent;
class UStaticMesh;

UENUM()
enum class ETempleLayer : uint8
{
	Tree,
	Grass,
	OuterGrass,
	Leaves,
	Pebbles,
	/** Weeds, bushes and garden plants: seen further than grass, thinner on low settings. */
	Plants
};

USTRUCT()
struct FTempleLayer
{
	GENERATED_BODY()
	UPROPERTY(VisibleAnywhere, Category = "Temple") ETempleLayer Type = ETempleLayer::Tree;
	/** Density step: 0 is always visible, 1 from Medium, 2 from High. */
	UPROPERTY(VisibleAnywhere, Category = "Temple") int32 Step = 0;
	UPROPERTY(VisibleAnywhere, Category = "Temple") TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Component;
};

/** Holds the instanced trees, grass, fallen leaves and pebbles. */
UCLASS()
class JIRATTEMPLE_API ATempleScatter : public AActor
{
	GENERATED_BODY()

public:
	ATempleScatter();

	UPROPERTY(VisibleAnywhere, Category = "Temple") TArray<FTempleLayer> ScatterLayers;

	void ApplyQuality(int32 FoliageQuality, bool bWind, bool bMobile);
	UHierarchicalInstancedStaticMeshComponent* AddLayer(UStaticMesh* Mesh, ETempleLayer Type, int32 Step, const TArray<FTransform>& Instances);
};
