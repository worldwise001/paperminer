# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/worldwise001/paperminer/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                           |    Stmts |     Miss |   Branch |   BrPart |   Cover |   Missing |
|------------------------------- | -------: | -------: | -------: | -------: | ------: | --------: |
| src/paperminer/\_\_init\_\_.py |        5 |        0 |        0 |        0 |    100% |           |
| src/paperminer/classify.py     |      186 |        5 |       66 |        4 |     96% |205, 236-238, 277-\>281, 300 |
| src/paperminer/cli.py          |       31 |        0 |        4 |        0 |    100% |           |
| src/paperminer/extract.py      |       50 |        4 |       20 |        5 |     87% |85, 101, 104, 107, 134-\>136 |
| src/paperminer/layout.py       |       62 |        0 |       22 |        0 |    100% |           |
| src/paperminer/model.py        |       50 |        0 |        8 |        0 |    100% |           |
| src/paperminer/names.py        |       50 |        0 |       10 |        0 |    100% |           |
| src/paperminer/parser.py       |       98 |        7 |       40 |        5 |     90% |34, 78, 97, 112-114, 130-\>132, 262 |
| src/paperminer/references.py   |      154 |        1 |       56 |        1 |     99% |       309 |
| src/paperminer/text.py         |       34 |        0 |       12 |        0 |    100% |           |
| **TOTAL**                      |  **720** |   **17** |  **238** |   **15** | **96%** |           |


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/worldwise001/paperminer/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/worldwise001/paperminer/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/worldwise001/paperminer/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/worldwise001/paperminer/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2Fworldwise001%2Fpaperminer%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/worldwise001/paperminer/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.