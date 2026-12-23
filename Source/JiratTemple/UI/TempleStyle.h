#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateTypes.h"

/** Colours and shapes shared by everything on the screen. */
namespace TempleStyle
{
	inline const FLinearColor Ink(0.012f, 0.009f, 0.008f, 0.86f);
	inline const FLinearColor Panel(0.055f, 0.032f, 0.024f, 0.92f);
	inline const FLinearColor Cell(1.f, 0.86f, 0.72f, 0.055f);
	inline const FLinearColor CellHover(1.f, 0.80f, 0.62f, 0.16f);
	inline const FLinearColor Clay(0.52f, 0.115f, 0.050f, 0.96f);
	inline const FLinearColor ClayHover(0.66f, 0.17f, 0.075f, 1.f);
	inline const FLinearColor Cream(0.96f, 0.88f, 0.76f, 1.f);
	inline const FLinearColor Dim(0.80f, 0.68f, 0.56f, 0.82f);

	/** A filled box with rounded corners. */
	const FSlateBrush* Rounded(const FLinearColor& Color, float Radius);
	/** Clay red when active, see-through otherwise. */
	const FButtonStyle& ButtonStyle(bool bActive);
	const FSliderStyle& SliderStyle();
	FSlateFontInfo Bold(int32 Size);
	FSlateFontInfo Regular(int32 Size);
}
