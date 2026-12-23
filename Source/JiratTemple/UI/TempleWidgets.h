#pragma once

#include "CoreMinimal.h"
#include "Widgets/SLeafWidget.h"

class ATempleController;

/** Something drawn over the whole screen that never takes clicks. */
class STempleOverlay : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(STempleOverlay) {}
		SLATE_ARGUMENT(TWeakObjectPtr<ATempleController>, Controller)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D::ZeroVector; }

protected:
	TWeakObjectPtr<ATempleController> Controller;
};

/** Floating joystick, drawn wherever the thumb lands. */
class STempleStick : public STempleOverlay
{
public:
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Rect, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
};

/** Four short lines that open up with every shot. */
class STempleCrosshair : public STempleOverlay
{
public:
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Rect, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
};
