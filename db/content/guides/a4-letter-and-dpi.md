---
title: A4, Letter and DPI, and how many pixels a print needs
description: The difference between A4 and US Letter, how to print one on the other, and why a poster needs far fewer pixels per inch than a photo.
topic: paper-sizes
---
Two questions cause most bad prints. Is the document set up for A4 or for US Letter? And does the picture have enough pixels?

## A4 and Letter

Most of the world uses A4. The US and Canada use Letter. They are close enough to look the same on a screen, and different enough to cut off a footer.

| | A4 | US Letter |
| --- | --- | --- |
| Millimetres | 210 × 297 | 215.9 × 279.4 |
| Inches | 8.27 × 11.69 | 8.5 × 11 |
| Pixels at 300 DPI | 2480 × 3508 | 2550 × 3300 |

A4 is 5.9 mm narrower and 17.6 mm taller. To print an A4 page on Letter, scale it to 94%. To print a Letter page on A4, scale it to 97%. "Fit to page" does this for you. "Actual size" does not, and that is when the edges go missing.

If a document will be printed in both places, keep the text inside the part they share, 210 × 279 mm, with normal margins inside that.

## Why A sizes are handy

Every A size has the same shape: the long side is about 1.414 times the short side. Cut A3 in half and you get two A4 sheets of exactly that shape. So a design can go up or down a size with no cropping. Letter and Tabloid do not share a shape, so the same trick leaves an uneven border.

## How many pixels

DPI is the number of dots, or pixels, per inch of paper. Multiply the paper size in inches by the DPI you want:

| Print | Pixels at 300 DPI | Megapixels |
| --- | --- | --- |
| 4 × 6 inch photo | 1200 × 1800 | 2.2 |
| A4 | 2480 × 3508 | 8.7 |
| A3 | 3508 × 4961 | 17.4 |

A 12-megapixel phone picture is enough for A4 at full quality.

## Posters need less

300 DPI is for things you hold. Eyes with normal vision separate details about one sixtieth of a degree apart, so what you need falls with distance:

| Viewed from | DPI that looks sharp |
| --- | --- |
| 30 cm | about 290 |
| 1 m | about 90 |
| 2 m | about 45 |

That is why the same 12-megapixel picture can look good on a wall poster. Text and thin lines are less forgiving than photos, so give them more.

## Before you print

- Changing the DPI value in a file does not add detail. Only more pixels do.
- Leave 3 mm of extra picture on every side if the print will be trimmed. Printers call this bleed.
- Check the shape as well as the pixel count. A phone picture is usually 4:3, which is not the shape of A4, so some of it will be cropped.

The [print size calculator](/tools/print-size-calculator) works both ways: pixels for a paper size, or how sharply your picture will print. Every size has [its own page](/paper-sizes).
