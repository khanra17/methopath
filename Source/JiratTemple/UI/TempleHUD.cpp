#include "UI/TempleHUD.h"
#include "Player/TempleController.h"
#include "Player/TempleVisitor.h"
#include "Settings/TempleSettings.h"
#include "UI/TempleStyle.h"
#include "UI/TempleWidgets.h"
#include "Weapon/TempleGun.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/Layout/SSafeZone.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SWidgetSwitcher.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "Temple"

namespace
{
	FText LevelName(int32 Level)
	{
		static const FText Names[] = { LOCTEXT("Low", "Low"), LOCTEXT("Medium", "Medium"), LOCTEXT("High", "High"), LOCTEXT("Ultra", "Ultra"), LOCTEXT("Cinematic", "Cinematic") };
		return Names[FMath::Clamp(Level, 0, 4)];
	}
}

void STempleHUD::Construct(const FArguments& InArgs)
{
	Controller = InArgs._Controller;
	bTouch = Controller.IsValid() && Controller->UsesTouch();
	SetVisibility(EVisibility::SelfHitTestInvisible);
	SetCanTick(true);

	ChildSlot
	[
		SNew(SOverlay)
		.Visibility(EVisibility::SelfHitTestInvisible)
		+ SOverlay::Slot()
		[
			SNew(STempleStick).Controller(Controller)
		]
		+ SOverlay::Slot()
		[
			SNew(SBox)
			.Visibility_Lambda([this]() { return !bOpen && !bHidden ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			[
				SNew(STempleCrosshair).Controller(Controller)
			]
		]
		+ SOverlay::Slot()
		[
			SNew(SDPIScaler)
			.Visibility(EVisibility::SelfHitTestInvisible)
			.DPIScale_Lambda([this]() { return Scale; })
			[
				SNew(SSafeZone)
				.Visibility(EVisibility::SelfHitTestInvisible)
				[
					SNew(SOverlay)
					.Visibility(EVisibility::SelfHitTestInvisible)
					+ SOverlay::Slot()[BuildPlay()]
					+ SOverlay::Slot()[SAssignNew(Menu, SBox).Visibility(EVisibility::Collapsed)[BuildMenu()]]
					+ SOverlay::Slot()
					[
						SNew(SBorder).BorderImage(TempleStyle::Rounded(FLinearColor(0.012f, 0.009f, 0.008f, 0.94f), 0.f)).HAlign(HAlign_Center).VAlign(VAlign_Center)
						.Visibility_Lambda([this]() { return Controller.IsValid() && Controller->IsTravelling() ? EVisibility::Visible : EVisibility::Collapsed; })
						[
							SNew(STextBlock).Text(LOCTEXT("Opening", "Opening...")).Font(TempleStyle::Bold(22)).ColorAndOpacity(TempleStyle::Cream)
						]
					]
				]
			]
		]
	];
}

void STempleHUD::Tick(const FGeometry& Geometry, const double CurrentTime, const float DeltaTime)
{
	SCompoundWidget::Tick(Geometry, CurrentTime, DeltaTime);
	Age += DeltaTime;
	FrameMs = FMath::Lerp(FrameMs, DeltaTime * 1000.f, 0.06f);
	const FVector2D Local(Geometry.GetLocalSize());
	// phones get larger controls; everything scales with the short side of the screen
	Scale = FMath::Clamp(static_cast<float>(FMath::Min(Local.X, Local.Y) / (bTouch ? 560.0 : 900.0)), 0.45f, 4.f);
}

void STempleHUD::ShowPage(int32 Index)
{
	Page = static_cast<EPage>(Index);
	if (Pages.IsValid())
	{
		Pages->SetActiveWidgetIndex(Index);
	}
}

void STempleHUD::SetMenuOpen(bool bNewOpen)
{
	bOpen = bNewOpen;
	if (Menu.IsValid())
	{
		Menu->SetVisibility(bOpen ? EVisibility::Visible : EVisibility::Collapsed);
	}
}

void STempleHUD::Changed(bool bCustom)
{
	UTempleSettings* S = UTempleSettings::Get();
	if (S && Controller.IsValid())
	{
		if (bCustom)
		{
			S->Preset = -1;
		}
		S->ApplyAll(Controller->GetWorld(), true);
	}
}

TSharedRef<SWidget> STempleHUD::Button(const FText& Label, TFunction<void()> OnClick, TFunction<bool()> IsActive, float Width)
{
	TSharedRef<SBox> Box = SNew(SBox).MinDesiredHeight(bTouch ? 46.f : 40.f);
	if (Width > 0.f)
	{
		Box->SetWidthOverride(Width);
	}
	// two stacked buttons so the highlight can follow live state
	auto Make = [&](bool bActive)
	{
		return SNew(SButton)
			.ButtonStyle(&TempleStyle::ButtonStyle(bActive))
			.HAlign(HAlign_Center).VAlign(VAlign_Center)
			.IsFocusable(false)
			.ContentPadding(FMargin(14.f, 6.f))
			.Visibility_Lambda([IsActive, bActive]() { return (IsActive ? IsActive() : false) == bActive ? EVisibility::Visible : EVisibility::Collapsed; })
			.OnClicked_Lambda([OnClick]() { OnClick(); return FReply::Handled(); })
			[
				SNew(STextBlock).Text(Label).Font(TempleStyle::Bold(13)).ColorAndOpacity(TempleStyle::Cream)
			];
	};
	Box->SetContent(SNew(SOverlay) + SOverlay::Slot()[Make(false)] + SOverlay::Slot()[Make(true)]);
	return Box;
}

TSharedRef<SWidget> STempleHUD::HoldButton(const FText& Label, float Value)
{
	return SNew(SBox).WidthOverride(74.f).HeightOverride(62.f)
	[
		SNew(SButton).ButtonStyle(&TempleStyle::ButtonStyle(false)).HAlign(HAlign_Center).VAlign(VAlign_Center).IsFocusable(false)
		.OnPressed_Lambda([this, Value]() { if (Controller.IsValid()) { Controller->SetVertical(Value); } })
		.OnReleased_Lambda([this]() { if (Controller.IsValid()) { Controller->SetVertical(0.f); } })
		[
			SNew(STextBlock).Text(Label).Font(TempleStyle::Bold(13)).ColorAndOpacity(TempleStyle::Cream)
		]
	];
}

TSharedRef<SWidget> STempleHUD::BuildPlay()
{
	auto Playing = [this]() { return !bOpen && !bHidden ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; };
	auto Flying = [this]() { const ATempleVisitor* V = Controller.IsValid() ? Controller->GetVisitor() : nullptr; return V && V->IsFlying(); };

	TSharedRef<SOverlay> Root = SNew(SOverlay).Visibility_Lambda(Playing);

	Root->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(20.f)
	[
		SNew(SHorizontalBox)
		.Visibility(EVisibility::SelfHitTestInvisible)
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.f, 0.f, 14.f, 0.f)
		[
			SNew(STextBlock)
			.Visibility_Lambda([]() { const UTempleSettings* S = UTempleSettings::Get(); return S && S->bShowFPS ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			.Text_Lambda([this]() { return FText::Format(LOCTEXT("FPS", "{0} fps  ({1} ms)"), FMath::RoundToInt(1000.f / FMath::Max(FrameMs, 0.1f)), FMath::RoundToInt(FrameMs)); })
			.Font(TempleStyle::Bold(14)).ColorAndOpacity(TempleStyle::Cream).ShadowOffset(FVector2D(1.f, 1.f)).ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.8f))
		]
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(SBox).Visibility(bTouch ? EVisibility::Visible : EVisibility::Collapsed)
			[
				Button(LOCTEXT("Fly", "Fly"), [this]() { if (Controller.IsValid()) { Controller->ToggleFlying(); } }, Flying, 84.f)
			]
		]
		+ SHorizontalBox::Slot().AutoWidth().Padding(10.f, 0.f, 0.f, 0.f)
		[
			SNew(SBox).Visibility(bTouch ? EVisibility::Visible : EVisibility::Collapsed)
			[
				Button(LOCTEXT("Menu", "Menu"), [this]() { if (Controller.IsValid()) { Controller->SetMenuOpen(true); } }, []() { return true; }, 96.f)
			]
		]
	];

	auto Gun = [this]() -> const ATempleGun* { return Controller.IsValid() ? Controller->GetGun() : nullptr; };
	Root->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 40.f, 34.f))
	[
		SNew(SBorder)
		.BorderImage(TempleStyle::Rounded(FLinearColor(0.010f, 0.009f, 0.008f, 0.58f), 12.f))
		.Padding(FMargin(22.f, 9.f, 24.f, 11.f))
		.Visibility_Lambda([Gun]() { const ATempleGun* W = Gun(); return W && W->IsOut() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Right)
			[
				SNew(STextBlock).Font(TempleStyle::Bold(10)).ColorAndOpacity(TempleStyle::Dim)
				.Text_Lambda([Gun]() { const ATempleGun* W = Gun(); return W && W->IsReloading() ? LOCTEXT("Reloading", "RELOADING") : LOCTEXT("Rifle", "RIFLE"); })
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom)
				[
					SNew(STextBlock).Font(TempleStyle::Bold(34)).ColorAndOpacity(TempleStyle::Cream)
					.Text_Lambda([Gun]() { const ATempleGun* W = Gun(); return FText::AsNumber(W ? W->GetAmmo() : 0); })
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(8.f, 0.f, 0.f, 6.f)
				[
					SNew(STextBlock).Font(TempleStyle::Regular(17)).ColorAndOpacity(TempleStyle::Dim)
					.Text_Lambda([Gun]() { const ATempleGun* W = Gun(); return FText::Format(INVTEXT("/ {0}"), W ? W->GetReserve() : 0); })
				]
			]
		]
	];

	if (bTouch)
	{
		Root->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(24.f)
		[
			SNew(SVerticalBox)
			.Visibility_Lambda([Flying]() { return Flying() ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; })
			+ SVerticalBox::Slot().AutoHeight()[HoldButton(LOCTEXT("Up", "Up"), 1.f)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 10.f, 0.f, 0.f)[HoldButton(LOCTEXT("Down", "Down"), -1.f)]
		];
	}

	Root->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(FMargin(20.f, 0.f, 20.f, 34.f))
	[
		SNew(SBorder)
		.BorderImage(TempleStyle::Rounded(TempleStyle::Ink, 12.f))
		.Padding(FMargin(20.f, 11.f))
		.Visibility_Lambda([this]() { return Age < 14.f ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
		.ColorAndOpacity_Lambda([this]() { return FLinearColor(1.f, 1.f, 1.f, FMath::Clamp((14.f - Age) / 2.f, 0.f, 1.f)); })
		.BorderBackgroundColor_Lambda([this]() { return FSlateColor(FLinearColor(1.f, 1.f, 1.f, FMath::Clamp((14.f - Age) / 2.f, 0.f, 1.f))); })
		[
			SNew(STextBlock)
			.Text(bTouch ? LOCTEXT("HintTouch", "Left thumb to walk   -   right thumb to look   -   push the stick further to run")
				: LOCTEXT("HintKeys", "W A S D  walk      Mouse  look      Shift  run      F  fly      G  gun      1-9  places      Esc  menu and graphics"))
			.Font(TempleStyle::Regular(13)).ColorAndOpacity(TempleStyle::Cream)
		]
	];
	return Root;
}

TSharedRef<SWidget> STempleHUD::BuildMenu()
{
	auto Tab = [this](const FText& Label, EPage Which)
	{
		return Button(Label, [this, Which]() { ShowPage(static_cast<int32>(Which)); }, [this, Which]() { return Page == Which; }, 190.f);
	};
	const float Gap = bTouch ? 8.f : 10.f;
	TSharedRef<SWidget> Result =
		SNew(SBorder)
		.BorderImage(TempleStyle::Rounded(FLinearColor(0.01f, 0.007f, 0.006f, 0.45f), 0.f))
		.HAlign(HAlign_Center).VAlign(VAlign_Center)
		.Padding(16.f)
		[
			SNew(SBox).WidthOverride(bTouch ? 900.f : 940.f).HeightOverride(bTouch ? 500.f : 640.f)
			[
				SNew(SBorder).BorderImage(TempleStyle::Rounded(TempleStyle::Panel, 18.f)).Padding(FMargin(26.f, 22.f))
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().Padding(0.f, 0.f, 26.f, 0.f)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(FText::FromString(Controller.IsValid() ? Controller->PlaceTitle : FString())).Font(TempleStyle::Bold(22)).ColorAndOpacity(TempleStyle::Cream)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 2.f, 0.f, 20.f)[SNew(STextBlock).Text(FText::FromString(Controller.IsValid() ? Controller->PlaceSubtitle : FString())).Font(TempleStyle::Regular(11)).ColorAndOpacity(TempleStyle::Dim)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, Gap)[Button(LOCTEXT("Continue", "Continue"), [this]() { if (Controller.IsValid()) { Controller->SetMenuOpen(false); } }, nullptr, 190.f)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, Gap)[Tab(LOCTEXT("Places", "Places"), EPage::Places)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, Gap)[Tab(LOCTEXT("Graphics", "Graphics"), EPage::Graphics)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, Gap)[Tab(LOCTEXT("Controls", "Controls"), EPage::Controls)]
						+ SVerticalBox::Slot().FillHeight(1.f)[SNew(SBox)]
						+ SVerticalBox::Slot().AutoHeight()[Button(LOCTEXT("Quit", "Quit"), [this]() { if (Controller.IsValid()) { Controller->QuitGame(); } }, nullptr, 190.f)]
					]
					+ SHorizontalBox::Slot().FillWidth(1.f)
					[
						SAssignNew(Pages, SWidgetSwitcher)
						+ SWidgetSwitcher::Slot()[BuildPlaces()]
						+ SWidgetSwitcher::Slot()[BuildGraphics()]
						+ SWidgetSwitcher::Slot()[BuildControls()]
					]
				]
			]
		];
	return Result;
}

TSharedRef<SWidget> STempleHUD::BuildPlaces()
{
	TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarVisibility(EVisibility::Collapsed);
	if (Controller.IsValid())
	{
		if (!Controller->OtherMapLabel.IsEmpty())
		{
			List->AddSlot().Padding(0.f, 0.f, 0.f, 18.f)
			[
				Button(FText::FromString(Controller->OtherMapLabel), [this]() { if (Controller.IsValid()) { Controller->SetMenuOpen(false); Controller->OpenOtherMap(); } }, []() { return true; })
			];
		}
		for (int32 i = 0; i < Controller->Viewpoints.Num(); ++i)
		{
			List->AddSlot().Padding(0.f, 0.f, 0.f, 10.f)
			[
				Button(FText::FromString(Controller->Viewpoints[i].Name), [this, i]() { if (Controller.IsValid()) { Controller->GoToViewpoint(i); Controller->SetMenuOpen(false); } })
			];
		}
	}
	return List;
}

TSharedRef<SWidget> STempleHUD::Row(const FText& Label, const FText& Hint, TSharedRef<SWidget> Control)
{
	TSharedRef<SVerticalBox> Text = SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(Label).Font(TempleStyle::Bold(13)).ColorAndOpacity(TempleStyle::Cream)];
	if (!Hint.IsEmpty())
	{
		Text->AddSlot().AutoHeight()[SNew(STextBlock).Text(Hint).Font(TempleStyle::Regular(10)).ColorAndOpacity(TempleStyle::Dim)];
	}
	return SNew(SBorder).BorderImage(TempleStyle::Rounded(TempleStyle::Cell, 10.f)).Padding(FMargin(16.f, 7.f, 8.f, 7.f))
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Text]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Control]
	];
}

TSharedRef<SWidget> STempleHUD::Cycle(TFunction<FText()> Value, TFunction<void(int32)> Step)
{
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth()[Button(INVTEXT("<"), [Step]() { Step(-1); }, nullptr, 52.f)]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
		[
			SNew(SBox).WidthOverride(136.f).HAlign(HAlign_Center)[SNew(STextBlock).Text_Lambda([Value]() { return Value(); }).Font(TempleStyle::Bold(13)).ColorAndOpacity(TempleStyle::Cream)]
		]
		+ SHorizontalBox::Slot().AutoWidth()[Button(INVTEXT(">"), [Step]() { Step(1); }, nullptr, 52.f)];
}

TSharedRef<SWidget> STempleHUD::Level(TFunction<int32(UTempleSettings*)> Get, TFunction<void(UTempleSettings*, int32)> Set)
{
	return Cycle(
		[Get]()
		{
			UTempleSettings* S = UTempleSettings::Get();
			return S ? LevelName(Get(S)) : FText::GetEmpty();
		},
		[this, Get, Set](int32 Step)
		{
			if (UTempleSettings* S = UTempleSettings::Get())
			{
				Set(S, FMath::Clamp(Get(S) + Step, 0, UTempleSettings::NumPresets() - 1));
				Changed();
			}
		});
}

TSharedRef<SWidget> STempleHUD::Toggle(TFunction<bool(UTempleSettings*)> Get, TFunction<void(UTempleSettings*, bool)> Set)
{
	return Cycle(
		[Get]() { UTempleSettings* S = UTempleSettings::Get(); return S && Get(S) ? LOCTEXT("On", "On") : LOCTEXT("Off", "Off"); },
		[this, Get, Set](int32) { if (UTempleSettings* S = UTempleSettings::Get()) { Set(S, !Get(S)); Changed(false); } });
}

TSharedRef<SWidget> STempleHUD::Slider(TFunction<float()> Get, TFunction<void(float)> Set, TFunction<FText()> Text, TFunction<void()> Done)
{
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
		[
			SNew(SBox).WidthOverride(176.f).HeightOverride(bTouch ? 46.f : 40.f)
			[
				SNew(SSlider).Style(&TempleStyle::SliderStyle()).IsFocusable(false)
				.Value_Lambda([Get]() { return Get(); })
				.OnValueChanged_Lambda([Set](float V) { Set(V); })
				.OnMouseCaptureEnd_Lambda([Done]() { Done(); })
			]
		]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
		[
			SNew(SBox).WidthOverride(64.f).HAlign(HAlign_Center)[SNew(STextBlock).Text_Lambda([Text]() { return Text(); }).Font(TempleStyle::Bold(13)).ColorAndOpacity(TempleStyle::Cream)]
		];
}

TSharedRef<SWidget> STempleHUD::BuildGraphics()
{
	const bool bMobile = UTempleSettings::IsMobile();
	TSharedRef<SHorizontalBox> Presets = SNew(SHorizontalBox);
	for (int32 i = 0; i < UTempleSettings::NumPresets(); ++i)
	{
		Presets->AddSlot().FillWidth(1.f).Padding(i ? 8.f : 0.f, 0.f, 0.f, 0.f)
		[
			Button(LevelName(i), [this, i]() { if (UTempleSettings* S = UTempleSettings::Get()) { S->ApplyPreset(i); Changed(false); } }, [i]() { const UTempleSettings* S = UTempleSettings::Get(); return S && S->Preset == i; })
		];
	}
	TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarVisibility(EVisibility::Collapsed).ConsumeMouseWheel(EConsumeMouseWheel::Always);
	auto Add = [&](const FText& Label, const FText& Hint, TSharedRef<SWidget> Control) { List->AddSlot().Padding(0.f, 0.f, 0.f, 8.f)[Row(Label, Hint, Control)]; };

	Add(LOCTEXT("Res", "Sharpness"), LOCTEXT("ResHint", "Lower this first if it feels slow"), Slider(
		[]() { const UTempleSettings* S = UTempleSettings::Get(); return S ? (S->RenderScale - 35.f) / 65.f : 1.f; },
		[](float V) { if (UTempleSettings* S = UTempleSettings::Get()) { S->RenderScale = FMath::RoundToFloat(35.f + V * 65.f); } },
		[]() { const UTempleSettings* S = UTempleSettings::Get(); return FText::Format(INVTEXT("{0}%"), FMath::RoundToInt(S ? S->RenderScale : 100.f)); },
		[this]() { Changed(); }));
	Add(LOCTEXT("Steady", "Smooth while moving"), LOCTEXT("SteadyHint", "Keeps walking and turning fluid"), Toggle([](UTempleSettings* S) { return S->bSteady; }, [](UTempleSettings* S, bool b) { S->bSteady = b; }));
	Add(LOCTEXT("Limit", "Frame rate limit"), FText::GetEmpty(), Cycle(
		[]() { const UTempleSettings* S = UTempleSettings::Get(); const int32 L = S ? FMath::RoundToInt(S->GetFrameRateLimit()) : 0; return L > 0 ? FText::Format(LOCTEXT("LimitFps", "{0} fps"), L) : LOCTEXT("NoLimit", "No limit"); },
		[this](int32 Step)
		{
			if (UTempleSettings* S = UTempleSettings::Get())
			{
				const TArray<float> Limits = { 30.f, 45.f, 60.f, 90.f, 120.f, 0.f };
				int32 i = Limits.IndexOfByPredicate([S](float L) { return FMath::IsNearlyEqual(L, S->GetFrameRateLimit(), 1.f); });
				S->SetFrameRateLimit(Limits[FMath::Clamp((i == INDEX_NONE ? 5 : i) + Step, 0, Limits.Num() - 1)]);
				Changed(false);
			}
		}));
	Add(LOCTEXT("Shadows", "Shadows"), LOCTEXT("ShadowsHint", "Low uses painted-in sunlight and shade"), Level([](UTempleSettings* S) { return S->GetShadowQuality(); }, [](UTempleSettings* S, int32 V) { S->SetShadowQuality(V); }));
	if (!bMobile)
	{
		Add(LOCTEXT("GI", "Bounced light"), LOCTEXT("GIHint", "High and above light the shade in real time"), Level([](UTempleSettings* S) { return S->GetGlobalIlluminationQuality(); }, [](UTempleSettings* S, int32 V) { S->SetGlobalIlluminationQuality(V); }));
		Add(LOCTEXT("Refl", "Reflections"), FText::GetEmpty(), Level([](UTempleSettings* S) { return S->GetReflectionQuality(); }, [](UTempleSettings* S, int32 V) { S->SetReflectionQuality(V); }));
	}
	if (UTempleSettings::SupportsNanite())
	{
		Add(LOCTEXT("Tree", "Tree detail"), LOCTEXT("TreeHint", "Every leaf = each leaf is its own 3D shape"), Cycle(
			[]() { static const FText T[] = { LOCTEXT("TreeA", "Light"), LOCTEXT("TreeB", "Full"), LOCTEXT("TreeC", "Every leaf") }; const UTempleSettings* S = UTempleSettings::Get(); return T[FMath::Clamp(S ? S->TreeDetail : 1, 0, 2)]; },
			[this](int32 Step) { if (UTempleSettings* S = UTempleSettings::Get()) { S->TreeDetail = FMath::Clamp(S->TreeDetail + Step, 0, 2); Changed(); } }));
	}
	else
	{
		Add(LOCTEXT("Tree", "Tree detail"), FText::GetEmpty(), Cycle(
			[]() { const UTempleSettings* S = UTempleSettings::Get(); return S && S->TreeDetail == 0 ? LOCTEXT("TreeA", "Light") : LOCTEXT("TreeB", "Full"); },
			[this](int32 Step) { if (UTempleSettings* S = UTempleSettings::Get()) { S->TreeDetail = FMath::Clamp(S->TreeDetail + Step, 0, 1); Changed(); } }));
	}
	Add(LOCTEXT("Foliage", "Grass and fallen leaves"), FText::GetEmpty(), Level([](UTempleSettings* S) { return S->GetFoliageQuality(); }, [](UTempleSettings* S, int32 V) { S->SetFoliageQuality(V); }));
	Add(LOCTEXT("Distance", "View distance"), LOCTEXT("DistanceHint", "How far away things keep their detail"), Level([](UTempleSettings* S) { return S->GetViewDistanceQuality(); }, [](UTempleSettings* S, int32 V) { S->SetViewDistanceQuality(V); }));
	Add(LOCTEXT("Textures", "Textures"), FText::GetEmpty(), Level([](UTempleSettings* S) { return S->GetTextureQuality(); }, [](UTempleSettings* S, int32 V) { S->SetTextureQuality(V); }));
	Add(LOCTEXT("AA", "Smooth edges"), FText::GetEmpty(), Level([](UTempleSettings* S) { return S->GetAntiAliasingQuality(); }, [](UTempleSettings* S, int32 V) { S->SetAntiAliasingQuality(V); }));
	Add(LOCTEXT("Post", "Glow and lens effects"), FText::GetEmpty(), Level([](UTempleSettings* S) { return S->GetPostProcessingQuality(); }, [](UTempleSettings* S, int32 V) { S->SetPostProcessingQuality(V); S->SetVisualEffectQuality(V); }));
	Add(LOCTEXT("Wind", "Wind in the leaves"), FText::GetEmpty(), Toggle([](UTempleSettings* S) { return S->bWind; }, [](UTempleSettings* S, bool b) { S->bWind = b; }));
	if (!bMobile)
	{
		Add(LOCTEXT("Rays", "Sun rays in the haze"), LOCTEXT("RaysHint", "Needs shadows on Medium or above"), Toggle([](UTempleSettings* S) { return S->bSunRays; }, [](UTempleSettings* S, bool b) { S->bSunRays = b; }));
		Add(LOCTEXT("VSync", "V-Sync"), LOCTEXT("VSyncHint", "Stops tearing; holds the screen's refresh rate"), Toggle([](UTempleSettings* S) { return S->IsVSyncEnabled(); }, [](UTempleSettings* S, bool b) { S->SetVSyncEnabled(b); }));
		Add(LOCTEXT("Full", "Full screen"), FText::GetEmpty(), Toggle([](UTempleSettings* S) { return S->GetFullscreenMode() != EWindowMode::Windowed; }, [](UTempleSettings* S, bool b)
		{
			S->SetFullscreenMode(b ? EWindowMode::WindowedFullscreen : EWindowMode::Windowed);
			const FIntPoint Desk = S->GetDesktopResolution();
			S->SetScreenResolution(b ? Desk : FIntPoint(Desk.X * 3 / 4, Desk.Y * 3 / 4));
		}));
	}
	Add(LOCTEXT("ShowFPS", "Show frame rate"), FText::GetEmpty(), Toggle([](UTempleSettings* S) { return S->bShowFPS; }, [](UTempleSettings* S, bool b) { S->bShowFPS = b; }));

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 14.f)[Presets]
		+ SVerticalBox::Slot().FillHeight(1.f)[List];
}

TSharedRef<SWidget> STempleHUD::BuildControls()
{
	TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	auto Add = [&](const FText& Label, TSharedRef<SWidget> Control) { Box->AddSlot().AutoHeight().Padding(0.f, 0.f, 0.f, 8.f)[Row(Label, FText::GetEmpty(), Control)]; };
	Add(LOCTEXT("Sens", "Look speed"), Slider(
		[]() { const UTempleSettings* S = UTempleSettings::Get(); return S ? (S->LookSensitivity - 0.2f) / 2.3f : 0.35f; },
		[](float V) { if (UTempleSettings* S = UTempleSettings::Get()) { S->LookSensitivity = 0.2f + V * 2.3f; } },
		[]() { const UTempleSettings* S = UTempleSettings::Get(); return FText::Format(INVTEXT("{0}%"), FMath::RoundToInt((S ? S->LookSensitivity : 1.f) * 100.f)); },
		[this]() { Changed(false); }));
	Add(LOCTEXT("FOV", "Field of view"), Slider(
		[]() { const UTempleSettings* S = UTempleSettings::Get(); return S ? (S->FieldOfView - 60.f) / 45.f : 0.5f; },
		[](float V) { if (UTempleSettings* S = UTempleSettings::Get()) { S->FieldOfView = FMath::RoundToFloat(60.f + V * 45.f); } },
		[]() { const UTempleSettings* S = UTempleSettings::Get(); return FText::AsNumber(FMath::RoundToInt(S ? S->FieldOfView : 80.f)); },
		[this]() { Changed(false); }));
	Add(LOCTEXT("Invert", "Invert up and down"), Toggle([](UTempleSettings* S) { return S->bInvertY; }, [](UTempleSettings* S, bool b) { S->bInvertY = b; }));
	const FText Help = bTouch
		? LOCTEXT("HelpTouch", "Left thumb: walk. Push the stick well past its ring to run.\nRight thumb: look around.\nFly: float like a drone. Use Up and Down to change height.")
		: LOCTEXT("HelpKeys", "W A S D or arrows: walk          Shift: run          Space: jump\nMouse: look around\nF: fly like a drone (E and Q for up and down)\nG: take out the gun or put it away. Left mouse: shoot, right mouse: aim, R: reload\n1 to 9: jump to a place          H: hide the on-screen text\nEsc or Tab: this menu\n\nA gamepad works too: sticks to move and look, Y to fly, Start for the menu.");
	Box->AddSlot().AutoHeight().Padding(4.f, 14.f, 0.f, 0.f)[SNew(STextBlock).Text(Help).Font(TempleStyle::Regular(12)).ColorAndOpacity(TempleStyle::Dim).LineHeightPercentage(1.35f).AutoWrapText(true)];
	return Box;
}

#undef LOCTEXT_NAMESPACE
