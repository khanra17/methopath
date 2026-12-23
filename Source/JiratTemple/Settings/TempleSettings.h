#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameUserSettings.h"
#include "TempleSettings.generated.h"

/** Everything the player can change in the menu. Saved to GameUserSettings.ini. */
UCLASS(config = GameUserSettings, configdonotcheckdefaults)
class JIRATTEMPLE_API UTempleSettings : public UGameUserSettings
{
	GENERATED_BODY()

public:
	static UTempleSettings* Get();

	/** The game has never run on this device. */
	static constexpr int32 NotChosen = -2;
	/** 0 Low, 1 Medium, 2 High, 3 Ultra, 4 Cinematic, -1 Custom */
	UPROPERTY(config) int32 Preset = NotChosen;
	/** 0 light leaf cards, 1 full leaf cards, 2 every leaf modelled (PC only) */
	UPROPERTY(config) int32 TreeDetail = 1;
	UPROPERTY(config) bool bWind = true;
	UPROPERTY(config) bool bSunRays = false;
	UPROPERTY(config) bool bShowFPS = false;
	UPROPERTY(config) bool bInvertY = false;
	UPROPERTY(config) float LookSensitivity = 1.f;
	UPROPERTY(config) float FieldOfView = 80.f;
	UPROPERTY(config) float RenderScale = 100.f;
	/** Full sharpness while standing still; while moving the picture is drawn a little smaller if that is needed to stay fluid. */
	UPROPERTY(config) bool bSteady = true;

	/** Picks a sensible preset for this device the first time the game runs. */
	void FirstRunSetup();
	void ApplyPreset(int32 NewPreset);
	/** Pushes every setting to the renderer and to the level. */
	void ApplyAll(UWorld* World, bool bSave);

	/** Call every frame: keeps the frame rate steady while the visitor walks or looks around. */
	void UpdateSteady(bool bMoving, float DeltaTime);

	static bool IsMobile();
	static bool SupportsNanite();
	static int32 NumPresets() { return IsMobile() ? 4 : 5; }

	virtual void SetToDefaults() override;

private:
	void ApplyScaling();
	void ApplyRenderer();
	void ApplyToLevel(UWorld& World) const;
	int32 BouncedLight() const;
	bool SteadyWanted() const { return bSteady && Preset != 4; }
	float MinScale() const;
	float TargetFps() const;
	void ResetAutoScale();
	void LowerScaleIfSlow(float DeltaTime);
	float MovingTime = 0.f;
	/** 1 while the engine may shrink the picture, 0 while it may not, -1 not decided yet */
	int32 SteadyMode = -1;

	// The engine resizes the picture every frame, but that needs graphics card timers. On phones without them the
	// size is lowered in a few steps until walking is fluid, then left alone.
	float AutoScale = 1.f;
	float AutoTime = 0.f;
	float AutoSlow = 0.f;
	int32 AutoFrames = 0;
	int32 AutoLate = 0;
	bool bAutoDone = false;
};
