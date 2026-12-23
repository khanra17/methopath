#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "TempleVisitor.generated.h"

class ATempleGun;
class UCameraComponent;

/** A visitor: walks at eye height, or floats like a drone. */
UCLASS()
class JIRATTEMPLE_API ATempleVisitor : public ACharacter
{
	GENERATED_BODY()
public:
	/** Camera height above the middle of the body (cm). */
	static constexpr float EyeHeight = 70.f;

	ATempleVisitor();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, Category = "Temple") TObjectPtr<UCameraComponent> Camera;
	/** PC only; empty on phones. */
	UPROPERTY() TObjectPtr<ATempleGun> Gun;

	void Drive(const FVector2D& Move, float Up, bool bFast);
	void SetFlying(bool bNewFlying);
	bool IsFlying() const { return bFlying; }

private:
	void SwayCamera(float DeltaSeconds);
	void StayInTheVillage();

	bool bFlying = false;
	float BobTime = 0.f;
	float BobAmount = 0.f;
	FVector LastSafe = FVector::ZeroVector;
};
