#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class ATempleController;
class SWidgetSwitcher;
class UTempleSettings;

/** On-screen controls, frame counter and the menu. */
class STempleHUD : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STempleHUD) {}
		SLATE_ARGUMENT(TWeakObjectPtr<ATempleController>, Controller)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& Geometry, const double CurrentTime, const float DeltaTime) override;

	void SetMenuOpen(bool bOpen);
	/** 0 places, 1 graphics, 2 controls */
	void ShowPage(int32 Index);
	void ToggleHidden() { bHidden = !bHidden; }

private:
	enum class EPage : uint8 { Places, Graphics, Controls };

	TSharedRef<SWidget> BuildPlay();
	TSharedRef<SWidget> BuildMenu();
	TSharedRef<SWidget> BuildPlaces();
	TSharedRef<SWidget> BuildGraphics();
	TSharedRef<SWidget> BuildControls();
	TSharedRef<SWidget> Button(const FText& Label, TFunction<void()> OnClick, TFunction<bool()> IsActive = nullptr, float Width = 0.f);
	TSharedRef<SWidget> HoldButton(const FText& Label, float Value);
	TSharedRef<SWidget> Row(const FText& Label, const FText& Hint, TSharedRef<SWidget> Control);
	TSharedRef<SWidget> Cycle(TFunction<FText()> Value, TFunction<void(int32)> Step);
	TSharedRef<SWidget> Slider(TFunction<float()> Get, TFunction<void(float)> Set, TFunction<FText()> Text, TFunction<void()> Done);
	TSharedRef<SWidget> Level(TFunction<int32(UTempleSettings*)> Get, TFunction<void(UTempleSettings*, int32)> Set);
	TSharedRef<SWidget> Toggle(TFunction<bool(UTempleSettings*)> Get, TFunction<void(UTempleSettings*, bool)> Set);

	/** Applies and saves the settings. Custom: they no longer match a preset. */
	void Changed(bool bCustom = true);

	TWeakObjectPtr<ATempleController> Controller;
	TSharedPtr<SWidget> Menu;
	TSharedPtr<SWidgetSwitcher> Pages;
	EPage Page = EPage::Places;
	bool bOpen = false;
	bool bHidden = false;
	bool bTouch = false;
	float Age = 0.f;
	float FrameMs = 16.f;
	float Scale = 1.f;
};
