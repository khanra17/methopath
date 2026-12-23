#include "TemplePictureTour.h"
#include "Player/TempleController.h"
#include "Settings/TempleSettings.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RHIGlobals.h"
#include "UnrealClient.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#include "ShaderCompiler.h"
#endif

namespace
{
	constexpr float LoadSeconds = 6.f;
	constexpr float MeasureSeconds = 2.5f;
	constexpr float SaveSeconds = 0.4f;

	/** A new graphics level can need new shaders; in the editor they are prepared while the game runs. */
	bool IsPreparing()
	{
#if WITH_EDITOR
		return (GShaderCompilingManager && GShaderCompilingManager->IsCompiling()) || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
#else
		return false;
#endif
	}
}

FTemplePictureTour::FTemplePictureTour(const FString& InFolder) : Folder(InFolder)
{
	FParse::Value(FCommandLine::Get(), TEXT("TemplePreset="), OnlyPreset);
	FParse::Value(FCommandLine::Get(), TEXT("TempleViews="), Views);
}

bool FTemplePictureTour::Tick(ATempleController& Player, float DeltaTime)
{
	Time += DeltaTime;
	++Frames;
	switch (Step)
	{
	case EStep::Loading:
		if (Time > LoadSeconds)
		{
			Views = FMath::Clamp(Views, 1, FMath::Max(Player.Viewpoints.Num(), 1));
			IFileManager::Get().MakeDirectory(*Folder, true);
			Visit(Player);
		}
		return false;
	case EStep::Settling:
		if (Time > 1.f && IsPreparing())
		{
			Time = 1.f;
		}
		// a new preset needs longer than a new place
		if (Time > (Shot % Views == 0 ? 7.f : 3.5f))
		{
			GoTo(EStep::Measuring);
			Started = FPlatformTime::Seconds();
		}
		return false;
	case EStep::Measuring:
		if (Time > MeasureSeconds)
		{
			Measure(Player);
			GoTo(EStep::Saving);
		}
		return false;
	case EStep::Saving:
		if (Time < SaveSeconds)
		{
			return false;
		}
		if (++Shot < Views * (OnlyPreset >= 0 ? 1 : UTempleSettings::NumPresets()))
		{
			Visit(Player);
			return false;
		}
		GoTo(EStep::Menu);
		return false;
	default:
		return Time > 1.5f && TickMenu(Player);
	}
}

void FTemplePictureTour::Visit(ATempleController& Player)
{
	if (Shot % Views == 0)
	{
		UTempleSettings* Settings = UTempleSettings::Get();
		Settings->ApplyPreset(Preset());
		Settings->ApplyAll(Player.GetWorld(), false);
	}
	Player.GoToViewpoint(Shot % Views);
	GoTo(EStep::Settling);
}

void FTemplePictureTour::Measure(ATempleController& Player)
{
	const double Ms = (FPlatformTime::Seconds() - Started) * 1000.0 / FMath::Max(Frames, 1);
	int32 W = 0, H = 0;
	Player.GetViewportSize(W, H);
	const FString Line = FString::Printf(TEXT("%s,%s,%s,%dx%d,%.0f%%,%.2f ms,%.1f fps\n"), *GRHIAdapterName, *ShotName(), *Player.Viewpoints[Shot % Views].Name, W, H, UTempleSettings::Get()->RenderScale, Ms, 1000.0 / Ms);
	FFileHelper::SaveStringToFile(Line, *(Folder / TEXT("timings.csv")), FFileHelper::EEncodingOptions::AutoDetect, &IFileManager::Get(), FILEWRITE_Append);
	FScreenshotRequest::RequestScreenshot(Folder / (ShotName() + TEXT(".png")), true, false);
}

bool FTemplePictureTour::TickMenu(ATempleController& Player)
{
	if (!FParse::Param(FCommandLine::Get(), TEXT("TempleMenu")) || MenuPage > 2)
	{
		return true;
	}
	// photograph the page that is open, then turn to the next one shortly after
	if (MenuPage >= 0 && Time < 2.f)
	{
		FScreenshotRequest::RequestScreenshot(Folder / FString::Printf(TEXT("menu_%d.png"), MenuPage), true, false);
		Time = 2.f;
		return false;
	}
	if (MenuPage >= 0 && Time < 2.f + SaveSeconds)
	{
		return false;
	}
	if (++MenuPage < 3)
	{
		Player.OpenMenuPage(MenuPage);
	}
	Time = 0.f;
	return false;
}
