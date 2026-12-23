#include "Weapon/TempleGun.h"
#include "Components/DecalComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"

namespace
{
	const FVector Hip(20.f, 12.2f, -12.4f);
	const FVector Sights(19.f, 0.f, -4.15f);
	const FVector Muzzle(86.f, 0.f, 0.f);
	const FVector Port(13.5f, 2.2f, 0.8f);
	constexpr float DrawSeconds = 0.62f;
	constexpr float ReloadSeconds = 1.9f;
	constexpr float FlashSeconds = 0.05f;
	/** The effects are drawn invisibly for this long after the map opens, so the very first shot already shows them. */
	constexpr float WarmUpSeconds = 5.f;

	// a stiff spring, stepped finely so it behaves the same at 20 and at 144 frames per second
	void Spring(float& Value, float& Speed, float Stiffness, float Damping, float DeltaSeconds)
	{
		const int32 Steps = FMath::Clamp(FMath::CeilToInt(DeltaSeconds / 0.004f), 1, 25);
		const float Dt = DeltaSeconds / Steps;
		for (int32 i = 0; i < Steps; ++i)
		{
			Speed += (-Value * Stiffness - Speed * Damping) * Dt;
			Value += Speed * Dt;
		}
	}

	/** The rifle, its shells and its smoke are only for show: nothing bumps into them and they cast no shadows. */
	void MakeCosmetic(UStaticMeshComponent& C)
	{
		C.SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C.SetCastShadow(false);
		C.bReceivesDecals = false;
		C.bAffectDistanceFieldLighting = false;
		C.bAffectDynamicIndirectLighting = false;
		C.SetVisibility(false);
	}
}

ATempleGun::ATempleGun()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Rig = CreateDefaultSubobject<USceneComponent>(TEXT("Rig"));
	Rig->SetupAttachment(RootComponent);
	Body = AddMesh(TEXT("Body"));
	Hands = AddMesh(TEXT("Hands"));
	Bolt = AddMesh(TEXT("Bolt"));
	Flash = AddMesh(TEXT("Flash"));
	FlashSide = AddMesh(TEXT("FlashSide"));
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Rig);
	Light->SetRelativeLocation(Muzzle + FVector(12.f, 0.f, 4.f));
	Light->SetIntensityUnits(ELightUnits::Unitless);
	Light->SetIntensity(0.f);
	Light->SetAttenuationRadius(900.f);
	Light->SetLightColor(FLinearColor(1.f, 0.62f, 0.30f));
	Light->SetCastShadows(false);
	Light->SetVisibility(false);
}

UStaticMeshComponent* ATempleGun::AddMesh(const TCHAR* Name)
{
	UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
	C->SetupAttachment(Rig);
	MakeCosmetic(*C);
	return C;
}

UStaticMeshComponent* ATempleGun::AddLoose(UStaticMesh* Mesh)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetUsingAbsoluteLocation(true);
	C->SetUsingAbsoluteRotation(true);
	C->SetUsingAbsoluteScale(true);
	C->SetStaticMesh(Mesh);
	MakeCosmetic(*C);
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	Kept.Add(C);
	return C;
}

void ATempleGun::BeginPlay()
{
	Super::BeginPlay();
	auto Get = [this](UClass* Class, const TCHAR* Name) -> UObject*
	{
		UObject* Found = StaticLoadObject(Class, nullptr, *FString::Printf(TEXT("/Game/Temple/Gun/%s.%s"), Name, Name));
		Kept.Add(Found);
		return Found;
	};
	auto Mesh = [&Get](const TCHAR* Name) { return Cast<UStaticMesh>(Get(UStaticMesh::StaticClass(), Name)); };
	auto Sound = [&Get](const TCHAR* Name) { return Cast<USoundBase>(Get(USoundBase::StaticClass(), Name)); };
	auto Material = [&Get](const TCHAR* Name) { return Cast<UMaterialInterface>(Get(UMaterialInterface::StaticClass(), Name)); };
	UStaticMesh* BodyMesh = Mesh(TEXT("SM_Gun"));
	UStaticMesh* ShellMesh = Mesh(TEXT("SM_GunShell"));
	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UMaterialInterface* PuffMaterial = Material(TEXT("M_GunPuff"));
	UMaterialInterface* FlashBase = Material(TEXT("M_GunFlash"));
	HoleMaterial = Material(TEXT("M_GunHole"));
	Kept.Add(Plane);
	if (!BodyMesh || !Plane || !PuffMaterial || !FlashBase)
	{
		return;
	}
	Body->SetStaticMesh(BodyMesh);
	Hands->SetStaticMesh(Mesh(TEXT("SM_GunHands")));
	Bolt->SetStaticMesh(Mesh(TEXT("SM_GunBolt")));
	FlashMaterial = UMaterialInstanceDynamic::Create(FlashBase, this);
	for (UStaticMeshComponent* C : { Flash.Get(), FlashSide.Get() })
	{
		C->SetStaticMesh(Plane);
		C->SetMaterial(0, FlashMaterial);
	}
	Shots = { Sound(TEXT("S_GunShot1")), Sound(TEXT("S_GunShot2")), Sound(TEXT("S_GunShot3")) };
	DrawSound = Sound(TEXT("S_GunDraw"));
	HideSound = Sound(TEXT("S_GunHide"));
	ReloadSound = Sound(TEXT("S_GunReload"));
	DrySound = Sound(TEXT("S_GunDry"));
	ShellSound = Sound(TEXT("S_GunShell"));
	HitSound = Sound(TEXT("S_GunHit"));
	for (int32 i = 0; i < 28; ++i)
	{
		FPuff P;
		P.Mesh = AddLoose(Plane);
		P.Mesh->SetTranslucentSortPriority(5);
		P.Material = UMaterialInstanceDynamic::Create(PuffMaterial, this);
		P.Material->SetScalarParameterValue(TEXT("Seed"), FMath::FRand());
		P.Mesh->SetMaterial(0, P.Material);
		Kept.Add(P.Material);
		Puffs.Add(P);
	}
	for (int32 i = 0; i < 10; ++i)
	{
		FShell S;
		S.Mesh = AddLoose(ShellMesh);
		Shells.Add(S);
	}
	bReady = true;
}

void ATempleGun::Play(USoundBase* Sound, float Volume, float Pitch)
{
	if (Sound)
	{
		UGameplayStatics::PlaySound2D(this, Sound, Volume, Pitch);
	}
}

void ATempleGun::Toggle()
{
	if (!bReady)
	{
		return;
	}
	bOut = !bOut;
	ReloadTime = 0.f;
	Play(bOut ? DrawSound : HideSound);
}

void ATempleGun::Reload()
{
	if (bReady && bOut && Out >= 1.f && ReloadTime <= 0.f && Ammo < MagazineSize)
	{
		ReloadTime = ReloadSeconds;
		Play(ReloadSound);
	}
}

void ATempleGun::Puff(const FVector& Where, const FVector& Velocity, float Life, float From, float To, float Strength, const FLinearColor& Tint)
{
	FPuff& P = Puffs[NextPuff];
	NextPuff = (NextPuff + 1) % Puffs.Num();
	P.Velocity = Velocity;
	P.Age = 0.f;
	P.Life = Life;
	P.From = From;
	P.To = To;
	P.Strength = Strength;
	P.Roll = FMath::FRandRange(0.f, 360.f);
	P.Mesh->SetWorldLocation(Where, false, nullptr, ETeleportType::ResetPhysics);
	P.Material->SetVectorParameterValue(TEXT("Tint"), Tint);
	P.Material->SetScalarParameterValue(TEXT("Fade"), 0.f);
}

APlayerController* ATempleGun::GetPlayer() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	return Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
}

FCollisionQueryParams ATempleGun::TraceParams() const
{
	FCollisionQueryParams Params(TEXT("Gun"), true, GetOwner());
	Params.AddIgnoredActor(this);
	return Params;
}

void ATempleGun::Fire()
{
	if (!bReady || !bOut || Out < 0.92f || Cooldown > 0.f || ReloadTime > 0.f)
	{
		return;
	}
	if (Ammo <= 0)
	{
		Play(DrySound);
		Cooldown = 0.3f;
		Reload();
		return;
	}
	const APlayerController* PC = GetPlayer();
	if (!PC)
	{
		return;
	}
	--Ammo;
	Cooldown = 0.105f;
	Play(Shots[FMath::RandRange(0, Shots.Num() - 1)], 1.f, FMath::FRandRange(0.97f, 1.03f));

	// recoil: the rifle jumps back and up, the view follows a little and settles again
	const float Hold = FMath::Lerp(1.f, 0.55f, Aim);
	BackSpeed += 175.f * Hold;
	RiseSpeed += 74.f * Hold;
	TwistSpeed += FMath::FRandRange(-38.f, 38.f) * Hold;
	KickSpeed += 26.f * Hold;
	Spread = FMath::Min(Spread + 0.7f, 1.6f);
	BoltTime = 0.f;
	FlashTime = FlashSeconds;
	FlashMaterial->SetScalarParameterValue(TEXT("Seed"), FMath::FRand());
	const float Size = FMath::FRandRange(0.30f, 0.40f);
	Flash->SetRelativeLocationAndRotation(Muzzle + FVector(4.f, 0.f, 0.f), FRotationMatrix::MakeFromZ(-FVector::ForwardVector).Rotator());
	Flash->SetRelativeScale3D(FVector(Size));
	FlashSide->SetRelativeLocationAndRotation(Muzzle + FVector(13.f, 0.f, 0.f), FRotator(0.f, 0.f, FMath::FRandRange(40.f, 80.f)));
	FlashSide->SetRelativeScale3D(FVector(Size * 1.15f, Size * 0.5f, 1.f));

	FVector Eye;
	FRotator View;
	PC->GetPlayerViewPoint(Eye, View);
	const FVector Tip = Rig->GetComponentTransform().TransformPosition(Muzzle);
	const FVector Forward = View.Vector();
	for (int32 i = 0; i < 4; ++i)
	{
		Puff(Tip + Forward * (4.f + 7.f * i), Forward * FMath::FRandRange(60.f, 220.f) + FVector(0.f, 0.f, FMath::FRandRange(12.f, 34.f)) + FMath::VRand() * 16.f, FMath::FRandRange(0.5f, 1.1f), 5.f, FMath::FRandRange(24.f, 42.f), 0.20f, FLinearColor(0.70f, 0.71f, 0.74f));
	}

	EjectShell();
	HitSomething(Eye, Forward);
}

void ATempleGun::EjectShell()
{
	const FTransform RigNow = Rig->GetComponentTransform();
	FShell& S = Shells[NextShell];
	NextShell = (NextShell + 1) % Shells.Num();
	S.Age = 0.f;
	S.bLanded = false;
	S.Velocity = RigNow.TransformVectorNoScale(FVector(FMath::FRandRange(-50.f, 10.f), FMath::FRandRange(170.f, 230.f), FMath::FRandRange(110.f, 165.f))) + GetOwner()->GetVelocity();
	S.Spin = FRotator(FMath::FRandRange(-900.f, 900.f), FMath::FRandRange(600.f, 1500.f), FMath::FRandRange(-500.f, 500.f));
	const FVector From = RigNow.TransformPosition(Port);
	S.Mesh->SetWorldLocationAndRotation(From, RigNow.GetRotation(), false, nullptr, ETeleportType::ResetPhysics);
	S.Mesh->SetVisibility(true);
	FHitResult Ground;
	const FVector Landing = From + S.Velocity * FVector(0.55f, 0.55f, 0.f);
	S.Floor = GetWorld()->LineTraceSingleByChannel(Ground, Landing + FVector(0.f, 0.f, 30.f), Landing - FVector(0.f, 0.f, 600.f), ECC_Visibility, TraceParams()) ? Ground.ImpactPoint.Z + 0.6f : From.Z - 160.f;
}

void ATempleGun::HitSomething(const FVector& Eye, const FVector& View)
{
	FHitResult Hit;
	const FVector Direction = FMath::VRandCone(View, FMath::DegreesToRadians(Aim > 0.8f ? 0.04f : 0.25f));
	if (!GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye + Direction * 30000.f, ECC_Visibility, TraceParams()))
	{
		return;
	}
	if (HoleMaterial)
	{
		FRotator Facing = (-Hit.ImpactNormal).Rotation();
		Facing.Roll = FMath::FRandRange(0.f, 360.f);
		if (UDecalComponent* Hole = UGameplayStatics::SpawnDecalAtLocation(this, HoleMaterial, FVector(5.f, 4.2f, 4.2f), Hit.ImpactPoint, Facing, 0.f))
		{
			// the village is not left with scars: marks fade after a while
			Hole->SetFadeScreenSize(0.0005f);
			Hole->SetFadeOut(12.f, 4.f, true);
		}
	}
	const FLinearColor Dust(0.66f, 0.58f, 0.47f);
	const float Far = FMath::Clamp(Hit.Distance / 1500.f, 1.f, 2.2f);
	for (int32 i = 0; i < 6; ++i)
	{
		const FVector Way = (Hit.ImpactNormal * 1.3f + FMath::VRand() * 0.8f).GetSafeNormal();
		Puff(Hit.ImpactPoint + Hit.ImpactNormal * 4.f, Way * FMath::FRandRange(40.f, 190.f) + FVector(0.f, 0.f, 25.f), FMath::FRandRange(0.55f, 1.25f), 7.f * Far, FMath::FRandRange(32.f, 62.f) * Far, 0.62f, Dust);
	}
	if (HitSound)
	{
		UGameplayStatics::PlaySound2D(this, HitSound, FMath::Clamp(700.f / FMath::Max(Hit.Distance, 1.f), 0.08f, 0.8f), FMath::FRandRange(0.9f, 1.1f));
	}
}

void ATempleGun::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetPlayer();
	if (!bReady || !PC)
	{
		return;
	}
	const float Dt = FMath::Min(DeltaSeconds, 0.1f);
	Cooldown = FMath::Max(Cooldown - Dt, 0.f);
	Out = FMath::Clamp(Out + (bOut ? Dt : -Dt * 1.5f) / DrawSeconds, 0.f, 1.f);
	for (UStaticMeshComponent* C : { Body.Get(), Hands.Get(), Bolt.Get() })
	{
		C->SetVisibility(Out > 0.f);
	}
	UpdateReload(Dt);
	Aim = FMath::FInterpTo(Aim, bAiming && bOut && ReloadTime <= 0.f ? 1.f : 0.f, Dt, 13.f);
	const float Speed = GetOwner()->GetVelocity().Size2D();
	Spread = FMath::FInterpTo(Spread, FMath::Clamp(Speed / 520.f, 0.f, 1.f) * 0.5f, Dt, 8.f);

	FRotator View = PC->GetControlRotation();
	UpdateRecoil(*PC, View, Dt);
	FVector Eye;
	FRotator Unused;
	PC->GetPlayerViewPoint(Eye, Unused);
	PlaceRifle(Eye, View, Speed, Dt);
	UpdateFlash(WarmUpEffects(Eye, View, Dt), DeltaSeconds);
	UpdatePuffs(Eye, Dt);
	UpdateShells(Dt);
}

void ATempleGun::UpdateReload(float Dt)
{
	if (ReloadTime > 0.f)
	{
		ReloadTime -= Dt;
		if (ReloadTime <= 0.f)
		{
			ReloadTime = 0.f;
			const int32 Take = FMath::Min(MagazineSize - Ammo, Reserve);
			Ammo += Take;
			Reserve -= Take;
			if (Reserve <= 0)
			{
				Reserve = SpareRounds; // only for show, so it never runs dry
			}
		}
	}
}

void ATempleGun::UpdateRecoil(APlayerController& PC, FRotator& View, float Dt)
{
	Spring(Back, BackSpeed, 420.f, 30.f, Dt);
	Spring(Rise, RiseSpeed, 260.f, 22.f, Dt);
	Spring(Twist, TwistSpeed, 240.f, 18.f, Dt);
	Spring(Kick, KickSpeed, 150.f, 19.f, Dt);
	if (FMath::Abs(Kick - KickDone) > 0.0005f)
	{
		View.Pitch = FMath::Clamp(FRotator::NormalizeAxis(View.Pitch) + (Kick - KickDone), -88.0, 88.0);
		KickDone = Kick;
		PC.SetControlRotation(View);
	}
}

void ATempleGun::PlaceRifle(const FVector& Eye, const FRotator& View, float Speed, float Dt)
{
	// the rifle trails a little behind quick turns and swings with the steps
	const FVector2D Turn(FRotator::NormalizeAxis(View.Yaw - LastView.Yaw), FRotator::NormalizeAxis(View.Pitch - LastView.Pitch));
	LastView = View;
	Lag = FMath::Vector2DInterpTo(Lag, (Turn / FMath::Max(Dt, 0.001f) * 0.012f).GetClampedToMaxSize(3.2f), Dt, 9.f);
	WalkAmount = FMath::FInterpTo(WalkAmount, FMath::Clamp(Speed / 210.f, 0.f, 1.6f), Dt, 6.f);
	Walk += Dt * FMath::Lerp(4.5f, 9.f, FMath::Clamp(Speed / 520.f, 0.f, 1.f));
	const float Calm = FMath::Lerp(1.f, 0.16f, Aim);
	const float Breath = GetWorld()->GetTimeSeconds();

	// pull the rifle in when standing right in front of a wall
	FHitResult Wall;
	const bool bWall = Out > 0.f && GetWorld()->LineTraceSingleByChannel(Wall, Eye, Eye + View.Vector() * 120.f, ECC_Visibility, TraceParams());
	Near = FMath::FInterpTo(Near, bWall ? 1.f - FMath::Clamp(Wall.Distance / 120.f, 0.f, 1.f) : 0.f, Dt, 10.f);

	const float Hidden = 1.f - FMath::InterpEaseOut(0.f, 1.f, Out, 2.6f);
	const float R = ReloadTime > 0.f ? FMath::Sin(FMath::Clamp((ReloadSeconds - ReloadTime) / ReloadSeconds, 0.f, 1.f) * PI) : 0.f;
	const float Reloading = FMath::Pow(R, 0.5f);
	FVector Place = FMath::Lerp(Hip, Sights, Aim);
	Place += FVector(-Back, 0.f, FMath::Sin(Breath * 1.4f) * 0.16f * Calm);
	Place += FVector(0.f, FMath::Sin(Walk) * 0.75f, -FMath::Abs(FMath::Cos(Walk)) * 0.62f) * WalkAmount * Calm;
	Place += FVector(0.f, -Lag.X * 0.42f, -Lag.Y * 0.36f) * Calm;
	Place += FVector(-9.f, 3.f, -36.f) * Hidden + FVector(-3.f, -2.f, -5.f) * Reloading + FVector(-34.f, 0.f, -9.f) * Near;
	FRotator Angle(Rise + FMath::Sin(Breath * 1.1f) * 0.22f * Calm, -1.4f * (1.f - Aim) + Twist * 0.4f, Twist);
	Angle += FRotator(-52.f, 20.f, 18.f) * Hidden;
	Angle += FRotator(15.f, 6.f, -24.f) * Reloading;
	Angle += FRotator(34.f, -12.f, 0.f) * Near;
	Angle += FRotator(-Lag.Y * 0.5f, -Lag.X * 0.65f, Lag.X * 1.1f + FMath::Sin(Walk) * 0.9f * WalkAmount) * Calm;
	Rig->SetRelativeLocationAndRotation(Place, Angle);

	BoltTime += Dt;
	const float Travel = BoltTime < 0.035f ? BoltTime / 0.035f : FMath::Clamp(1.f - (BoltTime - 0.035f) / 0.055f, 0.f, 1.f);
	Bolt->SetRelativeLocation(FVector(-6.5f * Travel, 0.f, 0.f));
}

bool ATempleGun::WarmUpEffects(const FVector& Eye, const FRotator& View, float Dt)
{
	Warm += Dt;
	if (Warm >= WarmUpSeconds || FlashTime > 0.f)
	{
		return false;
	}
	const FVector Ahead = Eye + View.Vector() * 60.f;
	FlashMaterial->SetScalarParameterValue(TEXT("Fade"), 0.f);
	for (UStaticMeshComponent* C : { Flash.Get(), FlashSide.Get() })
	{
		C->SetWorldLocation(Ahead);
		C->SetRelativeScale3D(FVector(0.1f));
	}
	if (Puffs[0].Life <= 0.f)
	{
		Puff(Ahead, FVector::ZeroVector, 5.f, 4.f, 4.f, 0.f, FLinearColor::Black);
	}
	FHitResult Spot;
	if (!bWarmHole && HoleMaterial && Warm > 1.f && GetWorld()->LineTraceSingleByChannel(Spot, Eye, Eye + View.Vector() * 3000.f, ECC_Visibility, TraceParams()))
	{
		bWarmHole = true;
		if (UDecalComponent* Dot = UGameplayStatics::SpawnDecalAtLocation(this, HoleMaterial, FVector(1.f, 0.3f, 0.3f), Spot.ImpactPoint, (-Spot.ImpactNormal).Rotation(), 3.f))
		{
			Dot->SetFadeScreenSize(0.f);
		}
	}
	return true;
}

void ATempleGun::UpdateFlash(bool bWarming, float DeltaSeconds)
{
	const bool bFlash = (FlashTime > 0.f && Out > 0.f) || bWarming;
	Flash->SetVisibility(bFlash);
	FlashSide->SetVisibility(bFlash);
	Light->SetVisibility(bFlash && !bWarming);
	if (bFlash && !bWarming)
	{
		const float Glow = FMath::Clamp(FlashTime / FlashSeconds, 0.25f, 1.f);
		FlashMaterial->SetScalarParameterValue(TEXT("Fade"), Glow);
		Light->SetIntensity(5200.f * Glow);
		FlashTime -= DeltaSeconds;
	}
}

void ATempleGun::UpdatePuffs(const FVector& Eye, float Dt)
{
	for (FPuff& P : Puffs)
	{
		const bool bAlive = P.Life > 0.f && P.Age < P.Life;
		P.Mesh->SetVisibility(bAlive);
		if (!bAlive)
		{
			continue;
		}
		P.Age += Dt;
		const float T = FMath::Clamp(P.Age / P.Life, 0.f, 1.f);
		P.Velocity *= FMath::Exp(-3.6f * Dt);
		const FVector Where = P.Mesh->GetComponentLocation() + P.Velocity * Dt;
		const FVector ToEye = (Eye - Where).GetSafeNormal();
		const FQuat Face = FRotationMatrix::MakeFromZ(ToEye).ToQuat() * FQuat(FVector::UpVector, FMath::DegreesToRadians(P.Roll + T * 25.f));
		P.Mesh->SetWorldTransform(FTransform(Face, Where, FVector(FMath::Lerp(P.From, P.To, FMath::Sqrt(T)) / 100.f * 2.f)));
		P.Material->SetScalarParameterValue(TEXT("Fade"), P.Strength * FMath::Min(T * 14.f, 1.f) * FMath::Square(1.f - T));
	}
}

void ATempleGun::UpdateShells(float Dt)
{
	for (FShell& S : Shells)
	{
		if (S.Age > 5.f)
		{
			S.Mesh->SetVisibility(false);
			continue;
		}
		S.Age += Dt;
		if (S.bLanded && S.Velocity.IsNearlyZero())
		{
			continue;
		}
		S.Velocity.Z -= 980.f * Dt;
		FVector Where = S.Mesh->GetComponentLocation() + S.Velocity * Dt;
		FRotator Angles = S.Mesh->GetComponentRotation() + S.Spin * Dt;
		if (Where.Z <= S.Floor && S.Velocity.Z < 0.f)
		{
			Where.Z = S.Floor;
			if (!S.bLanded)
			{
				Play(ShellSound, 0.7f, FMath::FRandRange(0.92f, 1.08f));
			}
			S.Velocity = S.bLanded ? FVector::ZeroVector : FVector(S.Velocity.X * 0.35f, S.Velocity.Y * 0.35f, -S.Velocity.Z * 0.28f);
			if (S.bLanded)
			{
				Angles.Pitch = Angles.Roll = 0.f;
			}
			S.Spin *= 0.4f;
			S.bLanded = true;
		}
		S.Mesh->SetWorldLocationAndRotation(Where, Angles);
	}
}
