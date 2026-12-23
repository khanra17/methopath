#include "TempleTestRunner.h"
#include "TempleGunTest.h"
#include "TemplePictureTour.h"
#include "TempleWalkTest.h"
#include "Player/TempleController.h"
#include "Settings/TempleSettings.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	TSharedPtr<FTempleTest> MakeTest()
	{
		FString Value;
		if (FParse::Value(FCommandLine::Get(), TEXT("TempleShots="), Value))
		{
			return MakeShared<FTemplePictureTour>(Value);
		}
		if (FParse::Value(FCommandLine::Get(), TEXT("TempleWalk="), Value))
		{
			return MakeShared<FTempleWalkTest>(Value);
		}
		if (FParse::Value(FCommandLine::Get(), TEXT("TempleGunTest="), Value))
		{
			return MakeShared<FTempleGunTest>(Value);
		}
		return nullptr;
	}
}

bool UTempleTestRunner::ShouldCreateSubsystem(UObject* Outer) const
{
	return Super::ShouldCreateSubsystem(Outer) && MakeTest().IsValid();
}

bool UTempleTestRunner::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game;
}

TStatId UTempleTestRunner::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UTempleTestRunner, STATGROUP_Tickables);
}

void UTempleTestRunner::Start(ATempleController& Player)
{
	bStarted = true;
	Test = MakeTest();
	Player.SetAutomated(true);
	int32 Preset = -1;
	UTempleSettings* Settings = UTempleSettings::Get();
	if (Settings && FParse::Value(FCommandLine::Get(), TEXT("TemplePreset="), Preset))
	{
		Settings->ApplyPreset(Preset);
		Settings->ApplyAll(GetWorld(), false);
	}
}

void UTempleTestRunner::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	ATempleController* Player = Cast<ATempleController>(GetWorld()->GetFirstPlayerController());
	if (!Player || !Player->GetVisitor() || Player->IsTravelling())
	{
		return;
	}
	if (!bStarted)
	{
		Start(*Player);
	}
	if (Test && Test->Tick(*Player, DeltaTime))
	{
		Test.Reset();
		Player->QuitGame();
	}
}
