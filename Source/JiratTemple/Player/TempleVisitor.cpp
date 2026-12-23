#include "Player/TempleVisitor.h"
#include "Settings/TempleSettings.h"
#include "Weapon/TempleGun.h"
#include "World/TempleEnvironment.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace
{
	constexpr float WalkSpeed = 210.f;
	constexpr float RunSpeed = 520.f;
	constexpr float FlySpeed = 480.f;
	constexpr float FastFlySpeed = 1400.f;
	/** Below this height (cm) the visitor has fallen through something and is put back. */
	constexpr float LostBelow = -400.f;
}

ATempleVisitor::ATempleVisitor()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(26.f, 84.f);
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(GetCapsuleComponent());
	Camera->SetRelativeLocation(FVector(0.f, 0.f, EyeHeight));
	Camera->bUsePawnControlRotation = true;
	Camera->SetFieldOfView(80.f);
	bUseControllerRotationYaw = true;

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxWalkSpeed = WalkSpeed;
	Move->MaxFlySpeed = FlySpeed;
	Move->MaxAcceleration = 900.f;
	Move->BrakingDecelerationWalking = 900.f;
	Move->BrakingDecelerationFlying = 900.f;
	Move->MaxStepHeight = 30.f;
	Move->SetWalkableFloorAngle(52.f);
	Move->JumpZVelocity = 330.f;
	Move->AirControl = 0.3f;
	Move->PerchRadiusThreshold = 8.f;
	Move->NavAgentProps.bCanCrouch = false;
}

void ATempleVisitor::BeginPlay()
{
	Super::BeginPlay();
	if (!UTempleSettings::IsMobile())
	{
		FActorSpawnParameters Params;
		Params.Owner = this;
		Gun = GetWorld()->SpawnActor<ATempleGun>(Params);
		if (Gun)
		{
			Gun->AttachToComponent(Camera, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		}
	}
}

void ATempleVisitor::SetFlying(bool bNewFlying)
{
	bFlying = bNewFlying;
	GetCharacterMovement()->SetMovementMode(bFlying ? MOVE_Flying : MOVE_Falling);
}

void ATempleVisitor::Drive(const FVector2D& Move, float Up, bool bFast)
{
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = bFast ? RunSpeed : WalkSpeed;
	Movement->MaxFlySpeed = bFast ? FastFlySpeed : FlySpeed;
	const FRotator View = GetControlRotation();
	const FRotator Level(0.f, View.Yaw, 0.f);
	AddMovementInput(FRotationMatrix(bFlying ? View : Level).GetUnitAxis(EAxis::X), Move.Y);
	AddMovementInput(FRotationMatrix(Level).GetUnitAxis(EAxis::Y), Move.X);
	if (bFlying && Up != 0.f)
	{
		AddMovementInput(FVector::UpVector, Up);
	}
}

void ATempleVisitor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	SwayCamera(DeltaSeconds);
	StayInTheVillage();
}

void ATempleVisitor::SwayCamera(float DeltaSeconds)
{
	const float Speed = bFlying || GetCharacterMovement()->IsFalling() ? 0.f : GetVelocity().Size2D();
	BobAmount = FMath::FInterpTo(BobAmount, FMath::Clamp(Speed / WalkSpeed, 0.f, 1.3f), DeltaSeconds, 5.f);
	BobTime += DeltaSeconds * FMath::Lerp(4.5f, 9.f, FMath::Clamp(Speed / RunSpeed, 0.f, 1.f));
	Camera->SetRelativeLocation(FVector(0.f, FMath::Sin(BobTime) * 0.7f * BobAmount, EyeHeight + FMath::Sin(BobTime * 2.f) * 1.1f * BobAmount));
}

void ATempleVisitor::StayInTheVillage()
{
	const FVector Here = GetActorLocation();
	if (TActorIterator<ATempleEnvironment> It(GetWorld()); It)
	{
		FVector Fixed = Here;
		const FVector2D Flat = FVector2D(Here.X, Here.Y) - It->Centre;
		if (Flat.Size() > It->MaxFlyRadius)
		{
			const FVector2D Edge = It->Centre + Flat.GetSafeNormal() * It->MaxFlyRadius;
			Fixed.X = Edge.X;
			Fixed.Y = Edge.Y;
		}
		Fixed.Z = FMath::Min(Fixed.Z, It->MaxFlyHeight);
		if (!Fixed.Equals(Here))
		{
			SetActorLocation(Fixed, false, nullptr, ETeleportType::TeleportPhysics);
		}
	}
	if (Here.Z < LostBelow)
	{
		SetActorLocation(LastSafe + FVector(0.f, 0.f, 60.f), false, nullptr, ETeleportType::ResetPhysics);
		GetCharacterMovement()->StopMovementImmediately();
	}
	else if (GetCharacterMovement()->IsMovingOnGround())
	{
		LastSafe = Here;
	}
}
