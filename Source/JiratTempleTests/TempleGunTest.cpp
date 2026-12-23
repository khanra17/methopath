#include "TempleGunTest.h"
#include "Player/TempleController.h"
#include "Weapon/TempleGun.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

bool FTempleGunTest::Tick(ATempleController& Player, float DeltaTime)
{
	ATempleGun* Gun = Player.GetGun();
	if (!Gun)
	{
		return true;
	}
	Time += DeltaTime;
	auto Picture = [this](const TCHAR* Name) { FScreenshotRequest::RequestScreenshot(Folder / Name, true, false); };
	auto At = [this](int32 Which, float When) { if (Step == Which && Time > When) { ++Step; return true; } return false; };

	if (At(0, 7.f)) { Gun->Toggle(); Player.SetControlRotation(Player.GetControlRotation() + FRotator(-3.f, 17.f, 0.f)); }
	if (At(1, 7.2f)) { Picture(TEXT("1_draw.png")); }
	if (At(2, 8.5f)) { Picture(TEXT("2_hold.png")); }
	if (At(3, 9.f)) { Gun->Fire(); Time = 9.f; }
	if (At(4, 9.004f)) { Picture(TEXT("3_shot.png")); }
	if (At(5, 9.12f)) { Picture(TEXT("4_after.png")); }
	if (At(6, 9.5f)) { Gun->Fire(); }
	if (At(7, 9.85f)) { Picture(TEXT("5_dust.png")); }
	if (At(8, 10.5f)) { Gun->SetAiming(true); }
	if (At(9, 11.5f)) { Picture(TEXT("6_aim.png")); }
	if (At(10, 11.9f)) { Gun->Fire(); }
	if (At(11, 13.f)) { Gun->SetAiming(false); Gun->Reload(); }
	if (At(12, 13.9f)) { Picture(TEXT("7_reload.png")); }
	if (At(13, 15.4f)) { Gun->Toggle(); }
	if (At(14, 16.6f)) { Picture(TEXT("8_away.png")); }
	return At(15, 17.2f);
}
