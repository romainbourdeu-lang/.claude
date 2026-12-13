# Compile tous les résumés ; copie les PDF dans pdf/ (sans fichiers de build).
# Usage : make | make verifier | make clean
# À ADAPTER : DETAILLE (document de référence lu par les autres via xr-hyper), ou le laisser vide.
DOCS     := $(sort $(wildcard resumes/[0-9]*/*.tex))
RC       := $(CURDIR)/resumes/commun/latexmkrc
COMMUN   := $(wildcard resumes/commun/*.sty) resumes/commun/glossaire.tex
DETAILLE :=

all: $(DOCS:.tex=.pdf)
	@mkdir -p pdf
	@for p in $^; do cp $$p pdf/; done
	@echo "PDF disponibles dans pdf/"; ls pdf

%.pdf: %.tex $(COMMUN)
	cd $(dir $<) && latexmk -r $(RC) -silent $(notdir $<)

ifneq ($(DETAILLE),)
$(filter-out $(DETAILLE),$(DOCS:.tex=.pdf)): $(DETAILLE)
endif

verifier:
	python3 -I outils/verifier_latex.py $(DOCS)

clean:
	for d in $(dir $(DOCS)); do (cd $$d && latexmk -r $(RC) -C); done
	rm -rf pdf

.PHONY: all clean verifier
