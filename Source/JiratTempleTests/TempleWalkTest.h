#pragma once

#include "TempleTestRunner.h"

class ATempleVisitor;

/**
 * Walks a route at four times the speed and writes down every place where the visitor gets stuck.
 * Each line of the route file is "T x y z" (put the visitor there) or "W x y" (walk there), in cm.
 * The result is written to Saved/Tests/<name of the route file>.
 */
class FTempleWalkTest : public FTempleTest
{
public:
	explicit FTempleWalkTest(const FString& InFile) : File(InFile) {}
	virtual bool Tick(ATempleController& Player, float DeltaTime) override;

private:
	void Next();
	void ReportStuck(ATempleVisitor& Visitor, const FVector2D& Goal);

	FString File;
	TArray<FString> Steps;
	FString Log;
	int32 Index = -1;
	float Time = 0.f;
	/** shortest distance to the goal so far */
	float Best = 0.f;
};
