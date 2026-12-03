# Optional build. No local neurips.sty; paper.tex uses article class as a
# stand-in. Swap in the venue style before submission.
PAPER := paper

.PHONY: all clean
all:
	latexmk -pdf -interaction=nonstopmode $(PAPER).tex

clean:
	rm -f $(PAPER).aux $(PAPER).log $(PAPER).pdf $(PAPER).bbl $(PAPER).blg $(PAPER).out $(PAPER).toc _sec/*.aux
