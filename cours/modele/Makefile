# Résumés de cours en LaTeX
#
#   make all        compile tout ; les PDF finaux sont rangés dans pdf/ (numérotés, à plat)
#   make NN-theme   un seul document, ex. make 05-etape-C
#   make verifier   compile et liste ce qui est à corriger (outils/verifier_latex.py)
#   make clean      supprime build/ et tout fichier de compilation égaré dans resumes/
#   make distclean  clean + supprime pdf/
#
# Chaque document est resumes/NN-theme/NN-theme.tex ; ses fichiers de compilation vont dans
# build/NN-theme/ et son PDF est copié dans pdf/NN-theme.pdf. latexmk décide lui-même de ce
# qui est à refaire : relancer make all ne recompile que ce qui a changé.

NOMS     := $(sort $(notdir $(patsubst %/,%,$(wildcard resumes/[0-9][0-9]-*/))))
PDFS     := $(NOMS:%=pdf/%.pdf)
RC       := $(CURDIR)/resumes/commun/latexmkrc
# À ADAPTER : document de référence dont les autres lisent le .aux (renvois.sty), ou vide.
DETAILLE :=

all: $(PDFS)
	@echo "$(words $(PDFS)) PDF dans pdf/ :"; ls -1 pdf

$(NOMS): %: pdf/%.pdf

ifneq ($(DETAILLE),)
# Les autres documents lisent build/$(DETAILLE)/*.aux (renvois cliquables xr-hyper)
$(filter-out pdf/$(DETAILLE).pdf,$(PDFS)): pdf/$(DETAILLE).pdf
endif

pdf/%.pdf: FORCE
	@mkdir -p build/$* pdf
	@echo "== $*"
	@cd resumes/$* && latexmk -r $(RC) -outdir=$(CURDIR)/build/$* -silent $*.tex >/dev/null \
	  || { echo "ÉCHEC $* : fin du journal build/$*/$*.log"; tail -25 $(CURDIR)/build/$*/$*.log; exit 1; }
	@cp build/$*/$*.pdf $@

FORCE:

verifier:
	python3 -I outils/verifier_latex.py $(foreach n,$(NOMS),resumes/$(n)/$(n).tex)

# Extensions produites par pdflatex, latexmk, glossaries, makeindex
EXTS := aux log toc out fls fdb_latexmk glo gls glg acn acr alg ist idx ind ilg lol synctex.gz xdv

clean:
	rm -rf build
	@for e in $(EXTS) pdf; do find resumes -name "*.$$e" -type f -not -path "resumes/commun/*" -print -delete; done

distclean: clean
	rm -rf pdf

.PHONY: all clean distclean verifier FORCE $(NOMS)
