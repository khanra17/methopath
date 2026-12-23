#pragma once

#include "CoreMinimal.h"
#include "CollisionQueryParams.h"
#include "GameFramework/Actor.h"
#include "TempleGun.generated.h"

class APlayerController;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

/** A rifle held in front of the camera. It starts put away; G takes it out and hides it again. */
UCLASS()
class JIRATTEMPLE_API ATempleGun : public AActor
{
	GENERATED_BODY()
public:
	ATempleGun();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	void Toggle();
	void Fire();
	void Reload();
	void SetAiming(bool bNewAiming) { bAiming = bNewAiming; }
	bool IsOut() const { return bOut; }
	/** 0 at the hip, 1 looking through the sights */
	float GetAim() const { return Aim; }
	/** opens the crosshair while shooting and walking */
	float GetSpread() const { return Spread; }
	int32 GetAmmo() const { return Ammo; }
	int32 GetReserve() const { return Reserve; }
	bool IsReloading() const { return ReloadTime > 0.f; }

private:
	/** smoke at the muzzle, dust where a bullet hits */
	struct FPuff
	{
		TObjectPtr<UStaticMeshComponent> Mesh;
		TObjectPtr<UMaterialInstanceDynamic> Material;
		FVector Velocity;
		float Age = 0.f;
		float Life = 0.f;
		float From = 1.f;
		float To = 1.f;
		float Strength = 1.f;
		float Roll = 0.f;
	};
	struct FShell
	{
		TObjectPtr<UStaticMeshComponent> Mesh;
		FVector Velocity;
		FRotator Spin;
		float Floor = 0.f;
		float Age = 100.f;
		bool bLanded = false;
	};

	static constexpr int32 MagazineSize = 30;
	static constexpr int32 SpareRounds = 90;

	/** a part of the rifle */
	UStaticMeshComponent* AddMesh(const TCHAR* Name);
	/** a piece that flies freely through the world: a puff or a shell */
	UStaticMeshComponent* AddLoose(UStaticMesh* Mesh);
	APlayerController* GetPlayer() const;
	FCollisionQueryParams TraceParams() const;

	void EjectShell();
	void HitSomething(const FVector& Eye, const FVector& View);
	void Puff(const FVector& Where, const FVector& Velocity, float Life, float From, float To, float Strength, const FLinearColor& Tint);
	void Play(USoundBase* Sound, float Volume = 1.f, float Pitch = 1.f);

	void UpdateReload(float Dt);
	void UpdateRecoil(APlayerController& PC, FRotator& View, float Dt);
	void PlaceRifle(const FVector& Eye, const FRotator& View, float Speed, float Dt);
	/** True while the effects are being prepared; see WarmUpSeconds. */
	bool WarmUpEffects(const FVector& Eye, const FRotator& View, float Dt);
	void UpdateFlash(bool bWarming, float DeltaSeconds);
	void UpdatePuffs(const FVector& Eye, float Dt);
	void UpdateShells(float Dt);

	UPROPERTY() TObjectPtr<USceneComponent> Rig;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Hands;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Bolt;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Flash;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> FlashSide;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> FlashMaterial;
	/** keeps everything loaded from disk and every loose piece alive */
	UPROPERTY() TArray<TObjectPtr<UObject>> Kept;
	TArray<USoundBase*> Shots;
	USoundBase* DrawSound = nullptr;
	USoundBase* HideSound = nullptr;
	USoundBase* ReloadSound = nullptr;
	USoundBase* DrySound = nullptr;
	USoundBase* ShellSound = nullptr;
	USoundBase* HitSound = nullptr;
	UMaterialInterface* HoleMaterial = nullptr;
	TArray<FPuff> Puffs;
	TArray<FShell> Shells;
	int32 NextPuff = 0;
	int32 NextShell = 0;

	bool bReady = false;
	bool bOut = false;
	bool bAiming = false;
	float Out = 0.f;
	float Aim = 0.f;
	float Spread = 0.f;
	float Cooldown = 0.f;
	float ReloadTime = 0.f;
	float FlashTime = 0.f;
	float BoltTime = 1.f;
	float Back = 0.f, BackSpeed = 0.f;
	float Rise = 0.f, RiseSpeed = 0.f;
	float Twist = 0.f, TwistSpeed = 0.f;
	float Kick = 0.f, KickSpeed = 0.f, KickDone = 0.f;
	float Near = 0.f;
	/** seconds since the map opened */
	float Warm = 0.f;
	bool bWarmHole = false;
	float Walk = 0.f, WalkAmount = 0.f;
	FVector2D Lag = FVector2D::ZeroVector;
	FRotator LastView = FRotator::ZeroRotator;
	int32 Ammo = MagazineSize;
	int32 Reserve = SpareRounds;
};
