# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'Camp2Code Gruppe 1'
copyright = '2026, Michael Dornseifer, Patrick Nardone, Christian Bauer, Alexander Fuks, Tobias Brandenburg, Stephan Augustyniak, Jacqueline Boll'
author = 'Michael Dornseifer, Patrick Nardone, Christian Bauer, Alexander Fuks, Tobias Brandenburg, Stephan Augustyniak, Jacqueline Boll'
release = '1.1'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration


import os, sys
# Projekt-Root
sys.path.insert(0, os.path.abspath("../.."))
# Unterordner src
sys.path.insert(0, os.path.abspath("../../src"))

extensions = ["sphinx.ext.autodoc",     # Docstrings automatisch einbinden
    "sphinx.ext.napoleon",    # Google/NumPy-Style Docstrings
    "sphinx.ext.viewcode",    # Quellcode verlinken
    "sphinx.ext.todo",        # TODOs anzeigen
    "sphinx.ext.githubpages"]

templates_path = ['_templates']
exclude_patterns = []



# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = "sphinx_rtd_theme"
html_static_path = ['_static']
