#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "TempleController.generated.h"

class ATempleGun;
class ATempleVisitor;
class STempleHUD;
class UTempleSettings;

/** A place listed in the menu. Comes from the target points in the level that are tagged "Viewpoint". */
struct FTempleViewpoint
{
	FString Name;
	FVector Location = FVector::ZeroVector;
	FRotator Rotation = FRotator::ZeroRotator;
	bool bAerial = false;
};

/** Reads keyboard, mouse, gamepad and touch, and owns the on-screen controls and the menu. */
UCLASS()
class JIRATTEMPLE_API ATempleController : public APlayerController
{
	GENERATED_BODY()
public:
	ATempleController();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void PlayerTick(float DeltaTime) override;
	virtual bool InputTouch(const FTouchId TouchId, const ETouchType::Type Type, const FVector2D& TouchLocation, const float Force, const uint64 Timestamp) override;

	void SetMenuOpen(bool bOpen);
	/** Opens the menu on one of its pages: 0 places, 1 graphics, 2 controls. */
	void OpenMenuPage(int32 Page);
	bool IsMenuOpen() const { return bMenuOpen; }

	void ToggleFlying();
	void GoToViewpoint(int32 Index);
	/** Leaves for the other map of this app (temple <-> home lanes). */
	void OpenOtherMap();
	bool IsTravelling() const { return !TravelTo.IsNone(); }
	void QuitGame();

	ATempleVisitor* GetVisitor() const;
	ATempleGun* GetGun() const;

	bool UsesTouch() const { return bTouchDevice; }
	/** Joystick state in viewport pixels, for the on-screen stick. */
	bool GetStick(FVector2D& OutOrigin, FVector2D& OutKnob) const;
	/** Held Up and Down buttons on the touch screen. */
	void SetVertical(float Value) { TouchVertical = Value; }

	/** For the automatic tests: the visitor no longer listens to the player. */
	void SetAutomated(bool bNewAutomated) { bAutomated = bNewAutomated; }

	TArray<FTempleViewpoint> Viewpoints;
	FString PlaceTitle;
	FString PlaceSubtitle;
	FString OtherMapLabel;

private:
	void ReadPlace();
	void OpenRequestedMap();
	void KeepSteady(float DeltaTime);
	/** How far the view is zoomed in by aiming; 1 is not at all. */
	float UpdateFieldOfView(const UTempleSettings& Settings);
	void HandleMenuKey();
	void HandleGun();
	void HandleLook(const UTempleSettings& Settings, float Zoom, float DeltaTime);
	void HandleMovement(ATempleVisitor& Visitor);
	void HandleShortcuts();

	TSharedPtr<STempleHUD> HUD;
	bool bMenuOpen = false;
	bool bAutomated = false;
	FRotator SteadyView = FRotator::ZeroRotator;

	FName OtherMap;
	FName TravelTo;
	int32 TravelFrames = 0;

	// left thumb walks, right thumb looks
	bool bTouchDevice = false;
	bool bStick = false;
	bool bLook = false;
	FTouchId StickId;
	FTouchId LookId;
	FVector2D StickOrigin = FVector2D::ZeroVector;
	FVector2D StickPos = FVector2D::ZeroVector;
	FVector2D LookPos = FVector2D::ZeroVector;
	FVector2D PendingLook = FVector2D::ZeroVector;
	float TouchVertical = 0.f;
};
