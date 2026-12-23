#include "UI/TempleStyle.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Styling/CoreStyle.h"

namespace TempleStyle
{
	const FSlateBrush* Rounded(const FLinearColor& Color, float Radius)
	{
		static TMap<FString, TSharedPtr<FSlateRoundedBoxBrush>> Cache;
		TSharedPtr<FSlateRoundedBoxBrush>& Brush = Cache.FindOrAdd(Color.ToString() + FString::SanitizeFloat(Radius));
		if (!Brush.IsValid())
		{
			Brush = MakeShared<FSlateRoundedBoxBrush>(Color, Radius);
		}
		return Brush.Get();
	}

	const FButtonStyle& ButtonStyle(bool bActive)
	{
		static FButtonStyle Styles[2];
		static bool bReady = false;
		if (!bReady)
		{
			for (int32 i = 0; i < 2; ++i)
			{
				Styles[i].SetNormal(*Rounded(i ? Clay : Cell, 10.f)).SetHovered(*Rounded(i ? ClayHover : CellHover, 10.f)).SetPressed(*Rounded(ClayHover, 10.f)).SetDisabled(*Rounded(Cell, 10.f)).SetNormalPadding(FMargin(0.f)).SetPressedPadding(FMargin(0.f));
			}
			bReady = true;
		}
		return Styles[bActive ? 1 : 0];
	}

	const FSliderStyle& SliderStyle()
	{
		static FSliderStyle Style;
		static bool bReady = false;
		if (!bReady)
		{
			FSlateRoundedBoxBrush Thumb(Cream, 13.f, FVector2f(26.f, 26.f));
			FSlateRoundedBoxBrush Bar(FLinearColor(1.f, 0.86f, 0.72f, 0.20f), 4.f);
			Style.SetNormalThumbImage(Thumb).SetHoveredThumbImage(Thumb).SetDisabledThumbImage(Thumb).SetNormalBarImage(Bar).SetHoveredBarImage(Bar).SetDisabledBarImage(Bar).SetBarThickness(8.f);
			bReady = true;
		}
		return Style;
	}

	FSlateFontInfo Bold(int32 Size)
	{
		return FCoreStyle::GetDefaultFontStyle(TEXT("Bold"), Size);
	}

	FSlateFontInfo Regular(int32 Size)
	{
		return FCoreStyle::GetDefaultFontStyle(TEXT("Regular"), Size);
	}
}
