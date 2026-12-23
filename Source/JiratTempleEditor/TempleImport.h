#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "TempleImport.generated.h"

class ATempleScatter;
class UMaterialInterface;
class UStaticMesh;

/** Brings the meshes exported from the Blender scene (.jtm) into the project. Used by the scripts in Tools/Import. */
UCLASS()
class UTempleImportLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Creates or refreshes a static mesh asset with its LODs, Nanite detail mesh, materials and collision. */
	UFUNCTION(BlueprintCallable, Category = "Temple")
	static UStaticMesh* ImportMesh(const FString& File, const FString& PackagePath, const TMap<FName, UMaterialInterface*>& Materials);

	/** Adds one instanced layer. File: float32 records of location (3), quaternion (4), scale (3). Layer: 0 tree, 1 grass, 2 outer grass, 3 leaves, 4 pebbles, 5 plants. */
	UFUNCTION(BlueprintCallable, Category = "Temple")
	static int32 AddScatterLayer(ATempleScatter* Actor, UStaticMesh* Mesh, int32 Layer, int32 Step, const FString& File);

	/** Place an actor in the open level. Works without an editor window, unlike the scripting spawn functions. */
	UFUNCTION(BlueprintCallable, Category = "Temple")
	static AActor* SpawnInLevel(TSubclassOf<AActor> ActorClass, const FTransform& Transform);
};
