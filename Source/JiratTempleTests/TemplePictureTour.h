#pragma once

#include "TempleTestRunner.h"

/**
 * Visits every place of the map in every graphics preset, saves a picture (p<preset>_v<place>.png) and the frame rate (timings.csv).
 * -TemplePreset=<n> uses one preset only, -TempleViews=<n> only the first n places, -TempleMenu adds pictures of the menu pages.
 */
class FTemplePictureTour : public FTempleTest
{
public:
	explicit FTemplePictureTour(const FString& InFolder);
	virtual bool Tick(ATempleController& Player, float DeltaTime) override;

private:
	enum class EStep : uint8 { Loading, Settling, Measuring, Saving, Menu };

	void GoTo(EStep NewStep) { Step = NewStep; Time = 0.f; Frames = 0; }
	void Visit(ATempleController& Player);
	void Measure(ATempleController& Player);
	bool TickMenu(ATempleController& Player);
	int32 Preset() const { return OnlyPreset >= 0 ? OnlyPreset : Shot / Views; }
	FString ShotName() const { return FString::Printf(TEXT("p%d_v%d"), Preset(), Shot % Views); }

	FString Folder;
	int32 OnlyPreset = -1;
	int32 Views = MAX_int32;
	EStep Step = EStep::Loading;
	int32 Shot = 0;
	int32 MenuPage = -1;
	float Time = 0.f;
	int32 Frames = 0;
	double Started = 0.0;
};
