#include "Player/TempleGameMode.h"
#include "Player/TempleController.h"
#include "Player/TempleVisitor.h"

ATempleGameMode::ATempleGameMode()
{
	DefaultPawnClass = ATempleVisitor::StaticClass();
	PlayerControllerClass = ATempleController::StaticClass();
}
