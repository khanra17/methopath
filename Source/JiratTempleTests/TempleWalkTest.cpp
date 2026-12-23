#include "TempleWalkTest.h"
#include "Player/TempleController.h"
#include "Player/TempleVisitor.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/WorldSettings.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

void FTempleWalkTest::Next()
{
	++Index;
	Time = 0.f;
	Best = 1.e9f;
}

bool FTempleWalkTest::Tick(ATempleController& Player, float DeltaTime)
{
	ATempleVisitor& Visitor = *Player.GetVisitor();
	Time += DeltaTime;
	if (Index < 0)
	{
		if (Time > 3.f)
		{
			FFileHelper::LoadFileToStringArray(Steps, *File);
			Player.GetWorldSettings()->SetTimeDilation(4.f);
			Next();
		}
		return false;
	}
	if (Index >= Steps.Num())
	{
		FFileHelper::SaveStringToFile(Log + TEXT("END\n"), *(FPaths::ProjectSavedDir() / TEXT("Tests") / FPaths::GetCleanFilename(File)));
		return true;
	}
	TArray<FString> Part;
	Steps[Index].ParseIntoArrayWS(Part);
	if (Part.Num() < 3)
	{
		Next();
		return false;
	}
	const FVector Here = Visitor.GetActorLocation();
	const FVector2D Goal(FCString::Atof(*Part[1]), FCString::Atof(*Part[2]));
	if (Part[0] == TEXT("T"))
	{
		Visitor.GetCharacterMovement()->StopMovementImmediately();
		Visitor.SetActorLocation(FVector(Goal, Part.IsValidIndex(3) ? FCString::Atof(*Part[3]) : Here.Z), false, nullptr, ETeleportType::TeleportPhysics);
		Next();
		return false;
	}
	const FVector2D Way = Goal - FVector2D(Here);
	const float Left = Way.Size();
	if (Left < 45.f)
	{
		Log += FString::Printf(TEXT("ok %d z=%.0f\n"), Index, Here.Z);
		Next();
		return false;
	}
	if (Left < Best - 12.f)
	{
		Best = Left;
		Time = 0.f;
	}
	if (Time > 2.f)
	{
		ReportStuck(Visitor, Goal);
		Visitor.SetActorLocation(FVector(Goal, Here.Z + 60.f), false, nullptr, ETeleportType::TeleportPhysics);
		Next();
		return false;
	}
	Visitor.AddMovementInput(FVector(Way / Left, 0.f), 1.f, true);
	return false;
}

void FTempleWalkTest::ReportStuck(ATempleVisitor& Visitor, const FVector2D& Goal)
{
	const FVector Here = Visitor.GetActorLocation();
	const FVector2D Way = Goal - FVector2D(Here);
	Log += FString::Printf(TEXT("STUCK %d at %.0f %.0f %.0f, %.0f cm before %.0f %.0f\n"), Index, Here.X, Here.Y, Here.Z, Way.Size(), Goal.X, Goal.Y);
	// what is in the way, at the feet and a step higher
	for (const float Up : { 1.f, 20.f })
	{
		FHitResult Hit;
		const FCollisionQueryParams Params(TEXT("Walk"), true, &Visitor);
		const FVector From = Here + FVector(0.f, 0.f, Up);
		if (Visitor.GetWorld()->SweepSingleByChannel(Hit, From, From + FVector(Way.GetSafeNormal(), 0.f) * 60.f, FQuat::Identity, ECC_Pawn, Visitor.GetCapsuleComponent()->GetCollisionShape(), Params))
		{
			const UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Hit.GetComponent());
			Log += FString::Printf(TEXT("   +%.0f: %s after %.0f cm, touches %.0f %.0f %.0f, facing %.2f %.2f %.2f%s\n"), Up, *GetNameSafe(Mesh ? Mesh->GetStaticMesh() : nullptr), Hit.Distance, Hit.ImpactPoint.X, Hit.ImpactPoint.Y, Hit.ImpactPoint.Z, Hit.ImpactNormal.X, Hit.ImpactNormal.Y, Hit.ImpactNormal.Z, Hit.bStartPenetrating ? TEXT(" (already inside)") : TEXT(""));
		}
	}
}
