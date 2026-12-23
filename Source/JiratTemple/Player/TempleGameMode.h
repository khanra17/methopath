#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "TempleGameMode.generated.h"

/** Puts a visitor with the temple controls into every map. */
UCLASS()
class JIRATTEMPLE_API ATempleGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ATempleGameMode();
};
