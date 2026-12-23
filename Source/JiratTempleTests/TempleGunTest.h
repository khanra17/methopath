#pragma once

#include "TempleTestRunner.h"

/** Takes the rifle out, shoots, aims, reloads and puts it away, with a picture of each. */
class FTempleGunTest : public FTempleTest
{
public:
	explicit FTempleGunTest(const FString& InFolder) : Folder(InFolder) {}
	virtual bool Tick(ATempleController& Player, float DeltaTime) override;

private:
	FString Folder;
	float Time = 0.f;
	int32 Step = 0;
};
