#include "Player/TempleController.h"
#include "Player/TempleVisitor.h"
#include "Settings/TempleSettings.h"
#include "UI/TempleHUD.h"
#include "Weapon/TempleGun.h"
#include "World/TempleEnvironment.h"
#include "Camera/CameraComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/TargetPoint.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	/** Touches left of this part of the screen move the stick, the others look around. */
	constexpr float StickSide = 0.42f;
	/** Aiming narrows the view to this part of its normal width. */
	constexpr float AimZoom = 0.70f;
	/** Sticks closer to the middle than this (squared) count as released. */
	constexpr double DeadZone = 0.03;
}

ATempleController::ATempleController()
{
	PrimaryActorTick.bCanEverTick = true;
	bShouldPerformFullTickWhenPaused = true;
}

void ATempleController::BeginPlay()
{
	Super::BeginPlay();
	bTouchDevice = UTempleSettings::IsMobile();
#if !UE_BUILD_SHIPPING
	// -TempleTouch shows the phone controls on a PC
	bTouchDevice |= FParse::Param(FCommandLine::Get(), TEXT("TempleTouch"));
#endif

	ReadPlace();
	OpenRequestedMap();
	if (UTempleSettings* Settings = UTempleSettings::Get())
	{
		Settings->FirstRunSetup();
		Settings->ApplyAll(GetWorld(), true);
	}
	if (GEngine && GEngine->GameViewport)
	{
		HUD = SNew(STempleHUD).Controller(this);
		GEngine->GameViewport->AddViewportWidgetContent(HUD.ToSharedRef(), 10);
	}
	SetMenuOpen(false);
	GoToViewpoint(0);
}

void ATempleController::EndPlay(const EEndPlayReason::Type Reason)
{
	if (HUD.IsValid() && GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(HUD.ToSharedRef());
	}
	HUD.Reset();
	Super::EndPlay(Reason);
}

void ATempleController::ReadPlace()
{
	for (TActorIterator<ATargetPoint> It(GetWorld()); It; ++It)
	{
		if (It->Tags.Num() >= 2 && It->Tags[0] == TEXT("Viewpoint"))
		{
			FTempleViewpoint V;
			V.Name = It->Tags[1].ToString().Replace(TEXT("_"), TEXT(" "));
			V.Location = It->GetActorLocation();
			V.Rotation = It->GetActorRotation();
			V.bAerial = It->Tags.Contains(TEXT("Aerial"));
			Viewpoints.Add(V);
		}
	}
	Viewpoints.Sort([](const FTempleViewpoint& A, const FTempleViewpoint& B) { return A.Name < B.Name; });
	for (FTempleViewpoint& V : Viewpoints)
	{
		// names are stored as "1 Where you stood" so they keep their order
		V.Name.RightChopInline(2);
	}
	if (TActorIterator<ATempleEnvironment> It(GetWorld()); It)
	{
		PlaceTitle = It->Title;
		PlaceSubtitle = It->Subtitle;
		OtherMap = It->OtherMap;
		OtherMapLabel = It->OtherMapLabel;
	}
}

/** -TempleMap=<name> starts in the other map. The "Start in ..." shortcuts use it. */
void ATempleController::OpenRequestedMap()
{
	FString Wanted;
	if (FParse::Value(FCommandLine::Get(), TEXT("TempleMap="), Wanted) && OtherMap.ToString().EndsWith(Wanted) && !GetWorld()->GetMapName().EndsWith(Wanted))
	{
		OpenOtherMap();
	}
}

void ATempleController::SetMenuOpen(bool bOpen)
{
	bMenuOpen = bOpen;
	bStick = bLook = false;
	TouchVertical = 0.f;
	if (HUD.IsValid())
	{
		HUD->SetMenuOpen(bOpen);
	}
	SetShowMouseCursor(bOpen && !bTouchDevice);
	if (bOpen || bTouchDevice)
	{
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		SetInputMode(Mode);
	}
	else
	{
		SetInputMode(FInputModeGameOnly());
	}
}

void ATempleController::OpenMenuPage(int32 Page)
{
	SetMenuOpen(true);
	if (HUD.IsValid())
	{
		HUD->ShowPage(Page);
	}
}

ATempleVisitor* ATempleController::GetVisitor() const
{
	return Cast<ATempleVisitor>(GetPawn());
}

ATempleGun* ATempleController::GetGun() const
{
	const ATempleVisitor* Visitor = GetVisitor();
	return Visitor ? Visitor->Gun : nullptr;
}

void ATempleController::ToggleFlying()
{
	if (ATempleVisitor* Visitor = GetVisitor())
	{
		Visitor->SetFlying(!Visitor->IsFlying());
	}
}

void ATempleController::GoToViewpoint(int32 Index)
{
	ATempleVisitor* Visitor = GetVisitor();
	if (!Visitor || !Viewpoints.IsValidIndex(Index))
	{
		return;
	}
	const FTempleViewpoint& V = Viewpoints[Index];
	Visitor->GetCharacterMovement()->StopMovementImmediately();
	Visitor->SetActorLocation(V.Location - FVector(0.f, 0.f, ATempleVisitor::EyeHeight), false, nullptr, ETeleportType::ResetPhysics);
	Visitor->SetFlying(V.bAerial);
	SetControlRotation(V.Rotation);
	if (PlayerCameraManager)
	{
		PlayerCameraManager->SetGameCameraCutThisFrame();
	}
}

void ATempleController::OpenOtherMap()
{
	if (!OtherMap.IsNone())
	{
		TravelTo = OtherMap;
		TravelFrames = 0;
	}
}

void ATempleController::QuitGame()
{
	UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
}

bool ATempleController::GetStick(FVector2D& OutOrigin, FVector2D& OutKnob) const
{
	OutOrigin = StickOrigin;
	OutKnob = StickPos;
	return bStick;
}

bool ATempleController::InputTouch(const FTouchId TouchId, const ETouchType::Type Type, const FVector2D& Location, const float Force, const uint64 Timestamp)
{
	int32 W = 1, H = 1;
	GetViewportSize(W, H);
	const bool bOnStick = bStick && StickId == TouchId;
	const bool bOnLook = bLook && LookId == TouchId;
	if (bMenuOpen)
	{
		bStick = bLook = false;
	}
	else if (Type == ETouchType::Ended)
	{
		bStick &= !bOnStick;
		bLook &= !bOnLook;
	}
	else if (Type == ETouchType::Began || (!bOnStick && !bOnLook && Type != ETouchType::ForceChanged))
	{
		const bool bLeft = Location.X < W * StickSide;
		if (bLeft && !bStick)
		{
			bStick = true;
			StickId = TouchId;
			StickOrigin = StickPos = Location;
		}
		else if (!bLeft && !bLook)
		{
			bLook = true;
			LookId = TouchId;
			LookPos = Location;
		}
	}
	else if (bOnStick)
	{
		StickPos = Location;
	}
	else if (bOnLook)
	{
		PendingLook += (Location - LookPos) * (72.0 / FMath::Max(H, 1));
		LookPos = Location;
	}
	return true;
}

void ATempleController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	KeepSteady(DeltaTime);

	if (IsTravelling())
	{
		// give the "opening" cover a few frames to appear before the map change blocks the screen
		if (++TravelFrames == 4)
		{
			UGameplayStatics::OpenLevel(this, TravelTo);
		}
		return;
	}

	ATempleVisitor* Visitor = GetVisitor();
	const UTempleSettings* Settings = UTempleSettings::Get();
	if (!Visitor || !Settings)
	{
		return;
	}
	if (bAutomated)
	{
		UpdateFieldOfView(*Settings);
		return;
	}
	HandleMenuKey();
	if (bMenuOpen)
	{
		if (Visitor->Gun)
		{
			Visitor->Gun->SetAiming(false);
		}
		PendingLook = FVector2D::ZeroVector;
		return;
	}
	HandleGun();
	HandleLook(*Settings, UpdateFieldOfView(*Settings), DeltaTime);
	HandleMovement(*Visitor);
	HandleShortcuts();
}

/** Tells the settings whether the picture is moving, so they can trade a little sharpness for smooth motion. */
void ATempleController::KeepSteady(float DeltaTime)
{
	UTempleSettings* Settings = UTempleSettings::Get();
	if (!Settings || DeltaTime <= 0.f)
	{
		return;
	}
	const FRotator View = GetControlRotation();
	const float Turn = FMath::Max(FMath::Abs(FRotator::NormalizeAxis(View.Yaw - SteadyView.Yaw)), FMath::Abs(FRotator::NormalizeAxis(View.Pitch - SteadyView.Pitch))) / DeltaTime;
	SteadyView = View;
	Settings->UpdateSteady(Turn > 6.f || (GetPawn() && GetPawn()->GetVelocity().SizeSquared() > 400.f), DeltaTime);
}

float ATempleController::UpdateFieldOfView(const UTempleSettings& Settings)
{
	const ATempleGun* Gun = GetGun();
	const float Zoom = FMath::Lerp(1.f, AimZoom, Gun ? Gun->GetAim() : 0.f);
	GetVisitor()->Camera->SetFieldOfView(Settings.FieldOfView * Zoom);
	return Zoom;
}

void ATempleController::HandleMenuKey()
{
	// Tab opens the menu, but Alt+Tab only switches windows
	const bool bAlt = IsInputKeyDown(EKeys::LeftAlt) || IsInputKeyDown(EKeys::RightAlt);
	if (WasInputKeyJustPressed(EKeys::Escape) || (WasInputKeyJustPressed(EKeys::Tab) && !bAlt) || WasInputKeyJustPressed(EKeys::Android_Back) || WasInputKeyJustPressed(EKeys::Gamepad_Special_Right))
	{
		SetMenuOpen(!bMenuOpen);
	}
}

void ATempleController::HandleGun()
{
	ATempleGun* Gun = GetGun();
	if (!Gun)
	{
		return;
	}
	if (WasInputKeyJustPressed(EKeys::G))
	{
		Gun->Toggle();
	}
	if (WasInputKeyJustPressed(EKeys::R))
	{
		Gun->Reload();
	}
	Gun->SetAiming(IsInputKeyDown(EKeys::RightMouseButton));
	if (WasInputKeyJustPressed(EKeys::LeftMouseButton))
	{
		Gun->Fire();
	}
}

void ATempleController::HandleLook(const UTempleSettings& Settings, float Zoom, float DeltaTime)
{
	const float Invert = Settings.bInvertY ? -1.f : 1.f;
	const float Speed = Settings.LookSensitivity * Zoom;
	FVector2D Look = PendingLook * 1.35 * Speed;
	Look.Y *= -Invert;
	PendingLook = FVector2D::ZeroVector;
	if (!bTouchDevice)
	{
		double DX = 0.0, DY = 0.0;
		GetInputMouseDelta(DX, DY);
		Look += FVector2D(DX, DY * Invert) * 1.6 * Speed;
	}
	const FVector2D Pad(GetInputAnalogKeyState(EKeys::Gamepad_RightX), GetInputAnalogKeyState(EKeys::Gamepad_RightY));
	if (Pad.SizeSquared() > DeadZone)
	{
		Look += FVector2D(Pad.X * FMath::Abs(Pad.X), Pad.Y * FMath::Abs(Pad.Y) * Invert) * 130.0 * DeltaTime * Speed;
	}
	FRotator View = GetControlRotation();
	View.Yaw += Look.X;
	View.Pitch = FMath::Clamp(FRotator::NormalizeAxis(View.Pitch) + Look.Y, -88.0, 88.0);
	View.Roll = 0.f;
	SetControlRotation(View);
}

void ATempleController::HandleMovement(ATempleVisitor& Visitor)
{
	auto Down = [this](const FKey& Key) { return IsInputKeyDown(Key) ? 1.f : 0.f; };
	FVector2D Move(Down(EKeys::D) + Down(EKeys::Right) - Down(EKeys::A) - Down(EKeys::Left), Down(EKeys::W) + Down(EKeys::Up) - Down(EKeys::S) - Down(EKeys::Down));
	bool bFast = IsInputKeyDown(EKeys::LeftShift) || IsInputKeyDown(EKeys::Gamepad_LeftThumbstick) || IsInputKeyDown(EKeys::Gamepad_LeftShoulder);
	const FVector2D Pad(GetInputAnalogKeyState(EKeys::Gamepad_LeftX), GetInputAnalogKeyState(EKeys::Gamepad_LeftY));
	if (Pad.SizeSquared() > DeadZone)
	{
		Move += Pad;
	}
	if (bStick)
	{
		int32 W = 1, H = 1;
		GetViewportSize(W, H);
		const FVector2D Drag = (StickPos - StickOrigin) / (H * 0.13);
		const double Size = Drag.Size();
		if (Size > 0.12)
		{
			Move += FVector2D(Drag.X, -Drag.Y) / FMath::Max(Size, 1.0);
			bFast |= Size > 1.55; // push the stick well past its ring to run
		}
	}
	if (Move.SizeSquared() > 1.0)
	{
		Move.Normalize();
	}
	const float Up = Down(EKeys::E) + Down(EKeys::SpaceBar) - Down(EKeys::Q) - Down(EKeys::LeftControl) + GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis) - GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis) + TouchVertical;
	Visitor.Drive(Move, FMath::Clamp(Up, -1.f, 1.f), bFast);

	if (!Visitor.IsFlying() && (WasInputKeyJustPressed(EKeys::SpaceBar) || WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom)))
	{
		Visitor.Jump();
	}
}

void ATempleController::HandleShortcuts()
{
	if (WasInputKeyJustPressed(EKeys::F) || WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Top))
	{
		ToggleFlying();
	}
	if (WasInputKeyJustPressed(EKeys::H) && HUD.IsValid())
	{
		HUD->ToggleHidden();
	}
	const FKey Numbers[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
	for (int32 i = 0; i < UE_ARRAY_COUNT(Numbers); ++i)
	{
		if (WasInputKeyJustPressed(Numbers[i]))
		{
			GoToViewpoint(i);
		}
	}
}
