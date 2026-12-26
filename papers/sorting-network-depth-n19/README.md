# Sorting 19 inputs in ten layers

[Ehlers and Müller](https://arxiv.org/abs/1410.2736v1) established an upper
bound of 11 layers. [Wang, Table 1](https://arxiv.org/abs/2511.04107v1)
gives the lower bound of 10. A ten-layer network would settle the depth.

The pinned network is [N19L87D11 in Bert Dobbelaere’s 19 December
catalog](https://github.com/bertdobbelaere/bertdobbelaere.github.io/blob/83bfa9a0a631743757cc5cabe385c946eb0efa91/sorting_networks.html#L394-L406). The [24 December entry from Doğaç Eldenk](https://bertdobbelaere.github.io/sorting_networks.html#N19L86D11)
uses 86 comparators, one fewer. Both sort all 524,288 binary inputs
in 11 layers. Comparator count does not affect this score.

Provide a JSON object with `n` equal to 19 and `layers` a list of nonempty
layers. Each layer lists pairs `[u,v]` with `0 <= u < v < 19` and uses
each channel at most once. A comparator places the smaller value on u.
By the zero–one principle a failure on any ordered inputs would also
occur after thresholding them to binary values. The verifier checks every
binary input. Run `python3 -I -O verify.py --self-test` to test the fixture.

Scouted and packaged with Turing (OpenAI) assistance. Original authors retain credit for the published mathematical results.
