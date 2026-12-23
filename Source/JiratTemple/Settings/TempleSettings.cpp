#include "Settings/TempleSettings.h"
#include "World/TempleEnvironment.h"
#include "World/TempleScatter.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "RHI.h"
#include "RHIGlobals.h"
#include "RenderUtils.h"
#include "Scalability.h"

namespace
{
	void SetCVar(const TCHAR* Name, float Value)
	{
		if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			Var->Set(Value, ECVF_SetByCode);
		}
	}
	void SetCVar(const TCHAR* Name, int32 Value)
	{
		if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			Var->Set(Value, ECVF_SetByCode);
		}
	}
}

UTempleSettings* UTempleSettings::Get()
{
	return GEngine ? Cast<UTempleSettings>(GEngine->GetGameUserSettings()) : nullptr;
}

bool UTempleSettings::IsMobile()
{
#if PLATFORM_ANDROID || PLATFORM_IOS
	return true;
#else
	return GMaxRHIFeatureLevel <= ERHIFeatureLevel::ES3_1;
#endif
}

bool UTempleSettings::SupportsNanite()
{
	return !IsMobile() && DoesPlatformSupportNanite(GMaxRHIShaderPlatform);
}

void UTempleSettings::SetToDefaults()
{
	Super::SetToDefaults();
	Preset = NotChosen;
	FrameRateLimit = 0.f;
	bSteady = true;
}

void UTempleSettings::FirstRunSetup()
{
	if (Preset != NotChosen)
	{
		return;
	}
	int32 Tier = 1;
	if (IsMobile())
	{
		// The Android device profile has already rated this phone's GPU.
		Tier = FMath::Clamp(Scalability::GetQualityLevels().ShadowQuality, 0, 3);
	}
	else
	{
		RunHardwareBenchmark();
		const int32 GPU = ScalabilityQuality.GlobalIlluminationQuality;
		Tier = FMath::Clamp(FMath::Min(GPU, ScalabilityQuality.ShadowQuality), 0, 3);
		if (!SupportsNanite())
		{
			Tier = FMath::Min(Tier, 1);
		}
		SetFullscreenMode(EWindowMode::WindowedFullscreen);
		SetScreenResolution(GetDesktopResolution());
		SetVSyncEnabled(true);
	}
	ApplyPreset(Tier);
}

/** Preset 0 Low, 1 Medium, 2 High, 3 Ultra, 4 Cinematic (PC only) */
void UTempleSettings::ApplyPreset(int32 NewPreset)
{
	Preset = FMath::Clamp(NewPreset, 0, NumPresets() - 1);
	const int32 P = Preset;
	SetViewDistanceQuality(P);
	SetAntiAliasingQuality(P);
	SetShadowQuality(P);
	SetGlobalIlluminationQuality(P);
	SetReflectionQuality(P);
	SetPostProcessingQuality(P);
	SetTextureQuality(P);
	SetVisualEffectQuality(P);
	SetFoliageQuality(P);
	SetShadingQuality(P);
	if (P == 4)
	{
		// Cinematic: everything at full resolution with the longest view distances. Light, shadow and reflection stay at
		// Ultra, because their film-render settings cost several times more for almost no visible gain.
		SetShadowQuality(3);
		SetGlobalIlluminationQuality(3);
		SetReflectionQuality(3);
	}
	bWind = P > 0;
	if (IsMobile())
	{
		const float Scale[] = { 62.f, 78.f, 90.f, 100.f };
		RenderScale = Scale[P];
		TreeDetail = P == 0 ? 0 : 1;
		bSunRays = false;
		SetFrameRateLimit(P == 0 ? 30.f : 60.f);
	}
	else
	{
		const float Scale[] = { 58.f, 80.f, 67.f, 75.f, 100.f };
		RenderScale = Scale[P];
		TreeDetail = P >= 2 && SupportsNanite() ? 2 : (P == 0 ? 0 : 1);
		bSunRays = P >= 2;
		SetFrameRateLimit(0.f);
	}
}

void UTempleSettings::ApplyAll(UWorld* World, bool bSave)
{
	if (!SupportsNanite())
	{
		TreeDetail = FMath::Min(TreeDetail, 1);
	}
	RenderScale = FMath::Clamp(RenderScale, 35.f, 100.f);
	SetResolutionScaleValueEx(RenderScale);
	ApplyNonResolutionSettings();
	if (!IsMobile() && !GIsEditor)
	{
		// borderless full screen always uses the monitor's own resolution; the Sharpness setting scales the picture instead
		if (GetFullscreenMode() == EWindowMode::WindowedFullscreen)
		{
			SetScreenResolution(GetDesktopResolution());
		}
		ApplyResolutionSettings(false);
	}
	ApplyScaling();
	ApplyRenderer();
	if (World)
	{
		ApplyToLevel(*World);
	}
	if (bSave)
	{
		SaveSettings();
	}
}

/** Drawing size, and how far it may drop while moving. */
void UTempleSettings::ApplyScaling()
{
	ResetAutoScale();
	SetCVar(TEXT("r.ScreenPercentage"), RenderScale);
	SetCVar(TEXT("r.DynamicRes.MaxScreenPercentage"), RenderScale);
	SetCVar(TEXT("r.DynamicRes.MinScreenPercentage"), MinScale());
	SetCVar(TEXT("r.DynamicRes.HistorySize"), 10);
	SetCVar(TEXT("r.DynamicRes.MinResolutionChangePeriod"), 5);
	SetCVar(TEXT("r.DynamicRes.OperationMode"), SteadyWanted() && GRHISupportsDynamicResolution ? 2 : 0);
}

/** 0 none, otherwise the global illumination level. Needs the desktop renderer. */
int32 UTempleSettings::BouncedLight() const
{
	return IsMobile() || GMaxRHIFeatureLevel < ERHIFeatureLevel::SM5 ? 0 : GetGlobalIlluminationQuality();
}

void UTempleSettings::ApplyRenderer()
{
	const bool bMobile = IsMobile();
	const int32 Smooth = GetAntiAliasingQuality(), Shadow = GetShadowQuality(), Grass = GetFoliageQuality(), Distance = GetViewDistanceQuality(), Bounce = BouncedLight();
	if (!bMobile)
	{
		// Modelled leaves need Nanite; it also brings the full resolution buildings and ground.
		SetCVar(TEXT("r.Nanite"), TreeDetail >= 2 ? 1 : 0);
		SetCVar(TEXT("r.Shadow.Virtual.Enable"), Shadow >= 2 && TreeDetail >= 2 ? 1 : 0);
		SetCVar(TEXT("r.VolumetricFog"), bSunRays && Shadow >= 1 ? 1 : 0);
		SetCVar(TEXT("r.MotionBlurQuality"), 0);
		// FXAA on Low, temporal upscaling above
		SetCVar(TEXT("r.AntiAliasingMethod"), Smooth == 0 ? 1 : Smooth == 1 ? 2 : 4);
	}
	else
	{
		// Forward renderer: MSAA is nearly free on tile based phones, FXAA for the weakest ones.
		SetCVar(TEXT("r.Mobile.AntiAliasing"), Smooth == 0 ? 0 : Smooth == 1 ? 1 : 3);
		SetCVar(TEXT("r.MSAACount"), Smooth >= 3 ? 4 : 2);
	}
	// without bounced light the open shade needs a little more sky
	SetCVar(TEXT("r.SkylightIntensityMultiplier"), Bounce >= 2 ? 1.f : Bounce == 1 ? 1.3f : 1.1f);
	SetCVar(TEXT("foliage.LODDistanceScale"), TreeDetail == 0 ? 0.6f : !bMobile ? 2.4f : Grass < 2 ? 0.55f : Grass == 2 ? 0.8f : 1.25f);
	SetCVar(TEXT("r.StaticMeshLODDistanceScale"), Distance == 0 ? 1.8f : Distance == 1 ? 1.2f : bMobile && Distance == 2 ? 1.f : 0.8f);
}

void UTempleSettings::ApplyToLevel(UWorld& World) const
{
	const bool bMobile = IsMobile();
	for (TActorIterator<ATempleEnvironment> It(&World); It; ++It)
	{
		It->ApplyQuality(GetShadowQuality(), BouncedLight(), bWind, bSunRays, bMobile);
	}
	for (TActorIterator<ATempleScatter> It(&World); It; ++It)
	{
		It->ApplyQuality(GetFoliageQuality(), bWind, bMobile);
	}
	// Weaker devices start the heaviest models one detail level down: half the triangles, hardly any visible change.
	// (The ground keeps its shape, or things standing on it would float.)
	const int32 Detail = GetViewDistanceQuality();
	const int32 Heavy = bMobile ? (Detail == 0 ? 6000 : Detail == 1 ? 20000 : Detail == 2 ? 70000 : MAX_int32) : (Detail == 0 ? 20000 : MAX_int32);
	for (TActorIterator<AStaticMeshActor> It(&World); It; ++It)
	{
		UStaticMeshComponent* C = It->GetStaticMeshComponent();
		const UStaticMesh* Mesh = C ? C->GetStaticMesh() : nullptr;
		if (!Mesh || Mesh->GetNumLODs() < 3 || Mesh->GetName().Contains(TEXT("Ground")))
		{
			continue;
		}
		const int32 First = Mesh->GetNumTriangles(0) > Heavy ? 1 : 0;
		if (C->MinLOD != First || C->bOverrideMinLOD != (First > 0))
		{
			C->bOverrideMinLOD = First > 0;
			C->MinLOD = First;
			C->MarkRenderStateDirty();
		}
	}
}

float UTempleSettings::MinScale() const
{
	return FMath::Min(RenderScale, FMath::Max(RenderScale * 0.74f, 40.f));
}

float UTempleSettings::TargetFps() const
{
	const float Limit = GetFrameRateLimit() > 0.f ? GetFrameRateLimit() : 1000.f;
	if (IsMobile())
	{
		return FMath::Min(Limit, 60.f);
	}
	// a whole fraction of the screen's refresh rate, so every picture stays on screen equally long
	const float Refresh = FMath::Max(FPlatformMisc::GetMaxRefreshRate(), 50);
	float Target = 60.f;
	for (int32 k = 1; k <= 5; ++k)
	{
		if (Refresh / k <= 76.f)
		{
			Target = Refresh / k >= 48.f ? Refresh / k : 60.f;
			break;
		}
	}
	return FMath::Min(Limit, Preset == 3 ? Target * 0.5f : Target);
}

void UTempleSettings::ResetAutoScale()
{
	AutoScale = 1.f;
	AutoTime = AutoSlow = 0.f;
	AutoFrames = AutoLate = 0;
	bAutoDone = false;
	SteadyMode = -1;
}

void UTempleSettings::UpdateSteady(bool bMoving, float DeltaTime)
{
	if (!SteadyWanted())
	{
		return;
	}
	MovingTime = bMoving ? 0.5f : FMath::Max(MovingTime - DeltaTime, 0.f);
	const bool bActive = MovingTime > 0.f;
	if (GRHISupportsDynamicResolution)
	{
		// Standing still there is time to draw every detail; walking or turning, fluid motion matters more. Without temporal
		// smoothing (Low) the change would show, so there the size simply follows the load.
		const int32 Mode = bActive || GetAntiAliasingQuality() == 0 ? 1 : 0;
		if (Mode != SteadyMode)
		{
			SteadyMode = Mode;
			SetCVar(TEXT("r.DynamicRes.FrameTimeBudget"), Mode ? 1000.f / TargetFps() : 100.f);
		}
		return;
	}
	if (bActive && !bAutoDone && DeltaTime < 0.25f)
	{
		LowerScaleIfSlow(DeltaTime);
	}
}

void UTempleSettings::LowerScaleIfSlow(float DeltaTime)
{
	AutoTime += DeltaTime;
	++AutoFrames;
	if (AutoTime < 1.f)
	{
		return;
	}
	const float Average = AutoTime / AutoFrames;
	AutoTime = 0.f;
	AutoFrames = 0;
	const bool bLate = Average > 1.15f / TargetFps();
	AutoLate = bLate ? AutoLate + 1 : 0;
	if (AutoLate < 2)
	{
		return;
	}
	AutoLate = 0;
	if (AutoSlow == 0.f)
	{
		AutoSlow = Average;
	}
	const float Lowest = MinScale() / RenderScale;
	if (AutoScale <= Lowest + 0.01f)
	{
		bAutoDone = true;
		if (Average > AutoSlow * 0.9f)
		{
			// drawing fewer pixels did not help, so give the sharpness back
			AutoScale = 1.f;
			SetCVar(TEXT("r.ScreenPercentage"), RenderScale);
		}
		return;
	}
	AutoScale = FMath::Max(AutoScale - 0.09f, Lowest);
	SetCVar(TEXT("r.ScreenPercentage"), RenderScale * AutoScale);
}
