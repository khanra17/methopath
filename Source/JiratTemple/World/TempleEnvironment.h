#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TempleEnvironment.generated.h"

class ADirectionalLight;
class AExponentialHeightFog;
class UMaterialParameterCollection;

/** Links the level's sun, fog and shared material parameters to the graphics menu. */
UCLASS()
class JIRATTEMPLE_API ATempleEnvironment : public AActor
{
	GENERATED_BODY()

public:
	ATempleEnvironment();

	UPROPERTY(EditAnywhere, Category = "Temple") TObjectPtr<UMaterialParameterCollection> Parameters;
	UPROPERTY(EditAnywhere, Category = "Temple") TObjectPtr<ADirectionalLight> Sun;
	UPROPERTY(EditAnywhere, Category = "Temple") TObjectPtr<AExponentialHeightFog> Fog;
	/** Middle of the area visitors can explore (cm), how far they can go from it and how high they can fly. */
	UPROPERTY(EditAnywhere, Category = "Temple") FVector2D Centre = FVector2D::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "Temple") float MaxFlyRadius = 6500.f;
	UPROPERTY(EditAnywhere, Category = "Temple") float MaxFlyHeight = 4600.f;
	/** Shown in the menu. */
	UPROPERTY(EditAnywhere, Category = "Temple") FString Title = TEXT("Jirat Temple");
	UPROPERTY(EditAnywhere, Category = "Temple") FString Subtitle = TEXT("A walk in the village");
	/** The other place in this app: map name and the text on its button. */
	UPROPERTY(EditAnywhere, Category = "Temple") FName OtherMap;
	UPROPERTY(EditAnywhere, Category = "Temple") FString OtherMapLabel;

	/** Called by the settings whenever the player changes the graphics. */
	void ApplyQuality(int32 ShadowQuality, int32 BouncedLight, bool bWind, bool bSunRays, bool bMobile);

private:
	/** Fog density set in the level, read the first time it is needed. */
	float HazeDensity = -1.f;
};
