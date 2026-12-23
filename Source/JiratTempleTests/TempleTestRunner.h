#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "TempleTestRunner.generated.h"

class ATempleController;

/** One automatic check. It drives the visitor instead of a player. */
class FTempleTest
{
public:
	virtual ~FTempleTest() = default;
	/** Called every frame. Returns true when the test is finished; the game then closes. */
	virtual bool Tick(ATempleController& Player, float DeltaTime) = 0;
};

/**
 * Runs one test when the game is started with one of these options (see Tools/Test):
 *   -TempleShots=<folder>    a picture and the frame rate of every place   (TemplePictureTour)
 *   -TempleWalk=<route file> walks a route and reports where it gets stuck (TempleWalkTest)
 *   -TempleGunTest=<folder>  draws, fires, aims and reloads the rifle      (TempleGunTest)
 *   -TemplePreset=<0 to 4>   use this graphics preset for the test; it is not saved
 */
UCLASS()
class UTempleTestRunner : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void Start(ATempleController& Player);

	TSharedPtr<FTempleTest> Test;
	bool bStarted = false;
};
