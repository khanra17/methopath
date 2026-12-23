#include "UI/TempleWidgets.h"
#include "Player/TempleController.h"
#include "Weapon/TempleGun.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"

namespace
{
	void DrawDisc(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, const FVector2D& Centre, double Radius, const FLinearColor& Color)
	{
		static const FSlateRoundedBoxBrush Brush(FLinearColor::White, 1000.f);
		FSlateDrawElement::MakeBox(Out, Layer, Geometry.ToPaintGeometry(FVector2f(Radius * 2.0, Radius * 2.0), FSlateLayoutTransform(FVector2f(Centre - FVector2D(Radius, Radius)))), &Brush, ESlateDrawEffect::None, Color);
	}

	/** A small white bar with a thin dark edge, so it shows on light and dark backgrounds. */
	void DrawBar(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, const FVector2D& Centre, const FVector2D& Extent, float Alpha)
	{
		const FSlateBrush* White = FCoreStyle::Get().GetBrush("GenericWhiteBox");
		auto Box = [&](int32 OnLayer, const FVector2D& E, const FLinearColor& Color)
		{
			FSlateDrawElement::MakeBox(Out, OnLayer, Geometry.ToPaintGeometry(FVector2f(E * 2.0), FSlateLayoutTransform(FVector2f(Centre - E))), White, ESlateDrawEffect::None, Color);
		};
		Box(Layer, Extent + FVector2D(1.0, 1.0), FLinearColor(0.f, 0.f, 0.f, Alpha * 0.45f));
		Box(Layer + 1, Extent, FLinearColor(1.f, 1.f, 1.f, Alpha));
	}
}

void STempleOverlay::Construct(const FArguments& InArgs)
{
	Controller = InArgs._Controller;
	SetVisibility(EVisibility::HitTestInvisible);
}

int32 STempleStick::OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Rect, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	const ATempleController* C = Controller.Get();
	if (!C || !C->UsesTouch() || C->IsMenuOpen())
	{
		return Layer;
	}
	const FVector2D Size(Geometry.GetLocalSize());
	const double Radius = Size.Y * 0.13;
	FVector2D Origin, Knob;
	const bool bHeld = C->GetStick(Origin, Knob);
	if (bHeld)
	{
		Origin /= Geometry.Scale;
		Knob = Origin + (Knob / Geometry.Scale - Origin).GetClampedToMaxSize(Radius * 1.55);
	}
	else
	{
		Origin = Knob = FVector2D(Size.Y * 0.27, Size.Y * 0.74);
	}
	const float Alpha = bHeld ? 0.34f : 0.16f;
	DrawDisc(Out, Layer, Geometry, Origin, Radius, FLinearColor(1.f, 0.93f, 0.84f, Alpha * 0.55f));
	DrawDisc(Out, Layer + 1, Geometry, Knob, Radius * 0.46, FLinearColor(1.f, 0.93f, 0.84f, Alpha * 1.7f));
	return Layer + 1;
}

int32 STempleCrosshair::OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Rect, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	const ATempleGun* Gun = Controller.IsValid() ? Controller->GetGun() : nullptr;
	if (!Gun || !Gun->IsOut())
	{
		return Layer;
	}
	const float Alpha = 0.92f * FMath::Clamp(1.f - Gun->GetAim() * 1.6f, 0.f, 1.f);
	const FVector2D Size(Geometry.GetLocalSize());
	const FVector2D Middle = Size * 0.5;
	const double Unit = Size.Y / 1080.0;
	const double Gap = (9.0 + 24.0 * Gun->GetSpread()) * Unit, Length = 17.0 * Unit, Thick = FMath::Max(3.2 * Unit, 1.5);
	for (const double Side : { -1.0, 1.0 })
	{
		DrawBar(Out, Layer, Geometry, Middle + FVector2D(Side * (Gap + Length * 0.5), 0.0), FVector2D(Length, Thick) * 0.5, Alpha);
		DrawBar(Out, Layer, Geometry, Middle + FVector2D(0.0, Side * (Gap + Length * 0.5)), FVector2D(Thick, Length) * 0.5, Alpha);
	}
	DrawBar(Out, Layer, Geometry, Middle, FVector2D(Thick, Thick) * 0.5, Alpha);
	return Layer + 1;
}
