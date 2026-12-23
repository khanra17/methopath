#include "World/TempleEnvironment.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"

ATempleEnvironment::ATempleEnvironment()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ATempleEnvironment::ApplyQuality(int32 ShadowQuality, int32 BouncedLight, bool bWind, bool bSunRays, bool bMobile)
{
	// How far real-time sun shadows reach. Beyond it the baked sun mask takes over, so the shade never disappears.
	float ShadowDistance = 0.f;
	if (ShadowQuality > 0)
	{
		const float Mobile[] = { 0.f, 1600.f, 3000.f, 4500.f, 4500.f };
		const float Desktop[] = { 0.f, 4500.f, 9000.f, 14000.f, 20000.f };
		ShadowDistance = bMobile ? Mobile[FMath::Clamp(ShadowQuality, 0, 4)] : Desktop[FMath::Clamp(ShadowQuality, 0, 4)];
	}
	if (Sun)
	{
		UDirectionalLightComponent* Light = Cast<UDirectionalLightComponent>(Sun->GetLightComponent());
		if (Light)
		{
			Light->SetDynamicShadowDistanceMovableLight(ShadowDistance);
			Light->SetDynamicShadowCascades(bMobile ? (ShadowQuality >= 3 ? 3 : ShadowQuality >= 2 ? 2 : 1) : (ShadowQuality >= 2 ? 4 : 3));
			Light->SetCastShadows(ShadowQuality > 0);
			Light->SetEnableLightShaftBloom(bSunRays);
		}
	}
	if (Fog && Fog->GetComponent())
	{
		if (HazeDensity < 0.f)
		{
			HazeDensity = Fog->GetComponent()->FogDensity;
		}
		// plain height fog looks thicker than the volumetric kind, so thin it out when sun rays are off
		Fog->GetComponent()->SetVolumetricFog(bSunRays && !bMobile);
		Fog->GetComponent()->SetFogDensity(HazeDensity * (bSunRays && !bMobile ? 1.f : 0.5f));
	}
	if (Parameters)
	{
		const bool bVirtualShadows = !bMobile && ShadowQuality >= 2;
		UKismetMaterialLibrary::SetScalarParameterValue(this, Parameters, TEXT("BakedSunStart"), ShadowQuality == 0 ? -100000.f : bVirtualShadows ? 1000000.f : ShadowDistance * 0.82f);
		UKismetMaterialLibrary::SetScalarParameterValue(this, Parameters, TEXT("BakedAO"), BouncedLight >= 2 ? 0.25f : BouncedLight == 1 ? 0.5f : 0.65f);
		UKismetMaterialLibrary::SetScalarParameterValue(this, Parameters, TEXT("Wind"), bWind ? 1.f : 0.f);
	}
}
