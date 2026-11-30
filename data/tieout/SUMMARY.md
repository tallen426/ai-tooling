# Tie-out: model figures vs EDGAR XBRL (as originally reported)

| ticker   |   xbrl_tested |   pass_rate |   ASSUMPTION_INPUT |   NOT_TESTED_GUIDANCE |   NOT_XBRL |   NO_XBRL_IN_CLAIMED_FILING |   OK |   OK_DERIVED |   OK_EXTRA_CONSOLIDATION_AXIS |   SOURCES_SCALE_LABEL |   SPLIT_ADJUSTED |   UNSOURCED_HARDCODE |   VALUE_MISMATCH |   VALUE_UNDER_OTHER_TAG |
|:---------|--------------:|------------:|-------------------:|----------------------:|-----------:|----------------------------:|-----:|-------------:|------------------------------:|----------------------:|-----------------:|---------------------:|-----------------:|------------------------:|
| AAPL     |          1880 |      1      |                 30 |                   244 |       2257 |                           0 | 1780 |            0 |                           100 |                     0 |                0 |                    0 |                0 |                       0 |
| ABNB     |          1399 |      0.9986 |                 28 |                   186 |        963 |                           0 | 1397 |            0 |                             0 |                     0 |                0 |                    0 |                0 |                       2 |
| AMZN     |          2353 |      1      |                 33 |                    40 |        676 |                           0 | 2344 |            0 |                             9 |                     0 |                0 |                    0 |                0 |                       0 |
| ANT      |             6 |      0      |                  4 |                     0 |        513 |                         226 |    0 |            0 |                             0 |                     6 |                0 |                    0 |                0 |                       0 |
| APP      |          1727 |      0.9994 |                 28 |                    90 |        596 |                           0 | 1707 |           11 |                             8 |                     0 |                0 |                    0 |                0 |                       1 |
| BABA     |          1074 |      1      |                 32 |                     0 |       1286 |                         935 | 1072 |            0 |                             2 |                     0 |                0 |                    0 |                0 |                       0 |
| BKNG     |          2018 |      1      |                 33 |                   146 |       1933 |                           0 | 2018 |            0 |                             0 |                     0 |                0 |                    0 |                0 |                       0 |
| CART     |          1022 |      0.9795 |                 18 |                    48 |        648 |                         163 | 1001 |            0 |                             0 |                     4 |                0 |                    0 |                0 |                      17 |
| COST     |          1846 |      1      |                 30 |                    48 |       1221 |                           0 | 1618 |            0 |                           228 |                     0 |                0 |                    0 |                0 |                       0 |
| DASH     |          1617 |      0.9975 |                 31 |                   178 |       1879 |                         135 | 1613 |            0 |                             0 |                     4 |                0 |                    0 |                0 |                       0 |
| EXPE     |          3237 |      0.9951 |                 33 |                    72 |       1344 |                           0 | 2630 |            0 |                           591 |                     0 |                0 |                    0 |                4 |                      12 |
| GOOGL    |          2279 |      0.9978 |                 33 |                    18 |        546 |                           0 | 2181 |            0 |                            93 |                     0 |                0 |                    0 |                0 |                       5 |
| MELI     |          2947 |      0.9986 |                 33 |                     0 |       2231 |                           0 | 2647 |            0 |                           296 |                     0 |                0 |                    0 |                0 |                       4 |
| META     |          2180 |      0.9927 |                 33 |                   186 |       1421 |                           0 | 2164 |            0 |                             0 |                     0 |                0 |                    0 |                0 |                      16 |
| MSFT     |          2293 |      0.9991 |                 31 |                     0 |          0 |                           0 | 2279 |            0 |                            12 |                     0 |                0 |                    0 |                0 |                       2 |
| NFLX     |          1654 |      1      |                 33 |                   388 |       1544 |                           0 | 1654 |            0 |                             0 |                     0 |                0 |                    0 |                0 |                       0 |
| PINS     |          1602 |      0.9307 |                 32 |                   138 |        980 |                         117 | 1491 |            0 |                             0 |                   110 |                0 |                    0 |                0 |                       1 |
| RBLX     |          1798 |      0.9355 |                 30 |                   364 |       1164 |                         124 | 1682 |            0 |                             0 |                   116 |                0 |                    0 |                0 |                       0 |
| RDDT     |           797 |      0.8557 |                 15 |                    50 |       2360 |                         141 |  682 |            0 |                             0 |                   104 |                0 |                    0 |                0 |                      11 |
| SHOP     |           757 |      0.9841 |                 15 |                    50 |       1553 |                           0 |  745 |            0 |                             0 |                     0 |               12 |                    0 |                0 |                       0 |
| TOST     |          1834 |      0.9809 |                 26 |                   168 |        809 |                           0 | 1799 |            0 |                             0 |                     0 |                0 |                    0 |                0 |                      35 |
| TTD      |          1569 |      0.9994 |                 33 |                    96 |       1011 |                           0 | 1568 |            0 |                             0 |                     0 |                0 |                    0 |                0 |                       1 |
| U        |          1948 |      0.9297 |                 31 |                   212 |       1322 |                         147 | 1811 |            0 |                             0 |                   137 |                0 |                    0 |                0 |                       0 |
| UBER     |          2481 |      0.9976 |                 32 |                   118 |       2869 |                         287 | 2416 |            0 |                            59 |                     6 |                0 |                    0 |                0 |                       0 |
| WMT      |          2518 |      0.9996 |                 32 |                   400 |       2850 |                           0 | 2375 |            0 |                           142 |                     0 |                0 |                    1 |                0 |                       0 |

## Findings by type

|                                    |   n |
|:-----------------------------------|----:|
| ('SOURCES_SCALE_LABEL', 'ANT')     |   6 |
| ('SOURCES_SCALE_LABEL', 'CART')    |   4 |
| ('SOURCES_SCALE_LABEL', 'DASH')    |   4 |
| ('SOURCES_SCALE_LABEL', 'PINS')    | 110 |
| ('SOURCES_SCALE_LABEL', 'RBLX')    | 116 |
| ('SOURCES_SCALE_LABEL', 'RDDT')    | 104 |
| ('SOURCES_SCALE_LABEL', 'U')       | 137 |
| ('SOURCES_SCALE_LABEL', 'UBER')    |   6 |
| ('SPLIT_ADJUSTED', 'SHOP')         |  12 |
| ('UNSOURCED_HARDCODE', 'WMT')      |   1 |
| ('VALUE_MISMATCH', 'EXPE')         |   4 |
| ('VALUE_UNDER_OTHER_TAG', 'ABNB')  |   2 |
| ('VALUE_UNDER_OTHER_TAG', 'APP')   |   1 |
| ('VALUE_UNDER_OTHER_TAG', 'CART')  |  17 |
| ('VALUE_UNDER_OTHER_TAG', 'EXPE')  |  12 |
| ('VALUE_UNDER_OTHER_TAG', 'GOOGL') |   5 |
| ('VALUE_UNDER_OTHER_TAG', 'MELI')  |   4 |
| ('VALUE_UNDER_OTHER_TAG', 'META')  |  16 |
| ('VALUE_UNDER_OTHER_TAG', 'MSFT')  |   2 |
| ('VALUE_UNDER_OTHER_TAG', 'PINS')  |   1 |
| ('VALUE_UNDER_OTHER_TAG', 'RDDT')  |  11 |
| ('VALUE_UNDER_OTHER_TAG', 'TOST')  |  35 |
| ('VALUE_UNDER_OTHER_TAG', 'TTD')   |   1 |
