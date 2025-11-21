# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'PI_Car1'
copyright = '2025, PI_Car_Group1'
author = 'PI_Car_Group1'
release = '1.0'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

import os, sys
# Projekt-Root
sys.path.insert(0, os.path.abspath("../.."))
# Unterordner src
sys.path.insert(0, os.path.abspath("../../src"))


extensions = [
    "sphinx.ext.autodoc",     # Docstrings automatisch einbinden
    "sphinx.ext.napoleon",    # Google/NumPy-Style Docstrings
    "sphinx.ext.viewcode",    # Quellcode verlinken
    "sphinx.ext.todo",        # TODOs anzeigen
    "sphinx.ext.githubpages", # für GitHub Pages
] 

templates_path = ['_templates']
exclude_patterns = []



# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = "sphinx_rtd_theme"
html_static_path = ['_static']
