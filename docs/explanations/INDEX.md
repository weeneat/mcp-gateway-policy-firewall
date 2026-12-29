# Building the MCP gateway, one commit at a time

An agent requests `hello.txt`, reads an instruction in the result, then wants to send data. Which bytes leave the machine, who decides, and what evidence survives? Follow that question from the first design sketch through the measured implementation.

Start at [01 · the contract](001-44f6765bf78b.md) for the whole story. For a shorter route, read 02 (bytes), 09 (proxy), 13 (permissions), 19 (audit), 22 (taint), 24 (consent) and 36 (measurement). See [the complete request trace](SYSTEM.md) to connect the parts at the pinned revision.

## Reading the evidence

Each chapter describes its own revision. Later versions may change the line numbers, arguments, behavior or tests. The commit links below open the corresponding chapters. Use the full ID to read a historical file from the repository root without switching branches.

```sh
rev=062f8a8408f02dd93a6d9827f36a83fb54d704ad
git show "$rev:mcp_firewall/rpc.py" | nl -ba
git diff "$rev^" "$rev" -- mcp_firewall/rpc.py
```

To try a chapter's commands, inspect that version first. For example, to run the codec test in a fresh directory on Linux with Python 3.14, use the same `rev` as above.

```sh
work=$(mktemp -d)
git archive "$rev" | tar -xf - -C "$work"
(cd "$work" && python3 -B -m unittest -v tests.test_rpc)
```

An export lacks Git metadata. If a test invokes the demo Git worker, initialize an empty scratch repository with `git -C "$work" init -q` first. Run the other examples from the exported root unless a chapter says otherwise. Loopback tests need permission to bind a local socket. Historical measurements describe the original workloads. Fresh tests check behavior without promising identical timings.

## Scope

Root through `073ab5b0f8bd6c9bbce9891c55e2090275e20883` inclusive. 42 of 42 chapters marked complete. No unfinished revision in this range.

The starting worktree had no staged, unstaged or untracked implementation changes. The guide itself is outside the pinned history.

## The contract and the wire protocol

|No.|Chapter|Commit|
|---:|---|---|
|01|[44f6765 · Where should an agent lose permission?](001-44f6765bf78b.md)|`44f6765bf78ba386d40e4ddd07537b1395e32c5b`|
|02|[062f8a8 · How many values does x have?](002-062f8a8408f0.md)|`062f8a8408f02dd93a6d9827f36a83fb54d704ad`|
|03|[5d0f40b · What exactly did the timer measure?](003-5d0f40b20db3.md)|`5d0f40b20db37b01f42a3da1e28599ebe37eaa6d`|
|04|[628abde · Why does setup take two messages?](004-628abde48f17.md)|`628abde48f177a9bc90ea98aef02e592d785a308`|
|05|[14027b9 · When can the reader safely continue?](005-14027b97fcdd.md)|`14027b97fcdddce0d8b1d1fbe3ead40e673e809a`|
|06|[61d5343 · How can we test a web tool without a network?](006-61d53435ca7b.md)|`61d53435ca7bcd9d1a8a344e8b19b74f68086976`|

## From a byte stream to a proxy

|No.|Chapter|Commit|
|---:|---|---|
|07|[fd541c3 · A pipe can stall in both directions](007-fd541c32efde.md)|`fd541c32efde718a761701afbe6fca50dd220b3b`|
|08|[b58f45a · A valid reply to the wrong request](008-b58f45a8c3c1.md)|`b58f45a8c3c1285ced4f50aef59bb1825810faa2`|
|09|[96e123c · Why the client says “rpc” and the worker sees 4](009-96e123cfbba9.md)|`96e123cfbba904996e04acb2433202f0c46f189a`|

## Which calls are legal?

|No.|Chapter|Commit|
|---:|---|---|
|10|[3610b86 · Which arguments may cross the boundary?](010-3610b86c3ffb.md)|`3610b86c3ffb3ade808b4b0caad371231359b80c`|
|11|[d039d3f · Where will the filesystem look?](011-d039d3f9b222.md)|`d039d3f9b222368351931bda74031496c7d8ce0e`|
|12|[4d3c4e1 · Who decides what the agent can discover?](012-4d3c4e1d8111.md)|`4d3c4e1d811119a224bfe1d9056564dcbab2f5e3`|
|13|[ea40f38 · Can an agent call a tool it cannot see?](013-ea40f38a7866.md)|`ea40f38a78665aa4b9013d572fa35bd59c09dd7a`|

## Multiple workers and a durable decision record

|No.|Chapter|Commit|
|---:|---|---|
|14|[26a1573 · Which worker actually handled the call?](014-26a1573e639e.md)|`26a1573e639e2c76a6c7f67d0ff6242a435704ca`|
|15|[17865ec · Read a file and query Git through one client](015-17865ec8dd0d.md)|`17865ec8dd0dcbc1912ab0fc880ebb8b25166e25`|
|16|[6389321 · What evidence should an empty audit log contain?](016-6389321094a3.md)|`6389321094a3d90a4252c1a84df4ff15ed76c466`|
|17|[dab7e61 · Append one decision without rereading the whole log](017-dab7e61aa75d.md)|`dab7e61aa75db3476eb4aa699a317be93d06b95b`|
|18|[5d65ae8 · Verify a log after 24 competing writes](018-5d65ae8b30e0.md)|`5d65ae8b30e03d1917c8629d418219a66300ce5f`|
|19|[73fe160 · Should an allowed request run when logging fails?](019-73fe160d3b56.md)|`73fe160d3b56d961dd1643bc43bca3a6c79e1c6a`|

## What the session remembers

|No.|Chapter|Commit|
|---:|---|---|
|20|[aba8118 · When two innocent text blocks form one secret](020-aba8118afe12.md)|`aba8118afe1276a5b8d337e76ef2b0520b453dc7`|
|21|[4c73ce9 · Why 499 milliseconds is too soon](021-4c73ce9bad5f.md)|`4c73ce9bad5f328ab1c7e307a7b7ef3ed5c17c27`|
|22|[5baeee7 · A redacted reply can still change the next decision](022-5baeee705ec9.md)|`5baeee705ec929d9f9ab24d1424ed47d7383bd70`|
|23|[c54e4b7 · Who gets to say yes?](023-c54e4b7064e6.md)|`c54e4b7064e601aa05e473e5097d9367a88e886a`|
|24|[93921f6 · Proving that only one deletion reached the filesystem](024-93921f64269b.md)|`93921f64269b3d3d26de2950369518e05a682cf6`|
|25|[f080da9 · Simulate the decision and carry its consequences forward](025-f080da9dcdea.md)|`f080da9dcdeaa851561d01a5619aa1a8ae41faeb`|

## Carrying the same decisions over HTTP

|No.|Chapter|Commit|
|---:|---|---|
|26|[b65028a · Decide who may submit bytes and where the message ends](026-b65028ac8ef1.md)|`b65028ac8ef1c3b9db8e3f809f77beaa9632a826`|
|27|[a6968a1 · Keep one socket alive without leaking its workers](027-a6968a1c8d4b.md)|`a6968a1c8d4bd2697e985635abf11ececcf2deac`|
|28|[4ffc5de · Announce the address for the next request](028-4ffc5dec2b98.md)|`4ffc5dec2b987bfdade4aee24b374d2c0328e044`|
|29|[b9d22b4 · HTTP 202 and the tool result travel separately](029-b9d22b42e73a.md)|`b9d22b42e73acfb5b4aaecc660fd32396dc227a5`|
|30|[3a22951 · Exercise both HTTP channels over loopback](030-3a22951cb9fd.md)|`3a22951cb9fdbd2b2cecc5c24c200d54a407d810`|
|31|[3e168b7 · Choose a transport without sharing session state](031-3e168b777349.md)|`3e168b77734955f87494a002bef8f697837d5d34`|

## How to test the claims

|No.|Chapter|Commit|
|---:|---|---|
|32|[f194ab6 · Did a denied request reach a worker?](032-f194ab6103c4.md)|`f194ab6103c46423293b9bd29028be17241a197f`|
|33|[ff83d71 · Prove that untrusted text arrived before testing the next call](033-ff83d71fdd9c.md)|`ff83d71fdd9c3173ee60ff5c530efee6e749e165`|
|34|[be1beaa · Decide which reply a timer belongs to](034-be1beaa49f9b.md)|`be1beaa49f9b30fd7b692c4971a1fd229dfb1d7e`|
|35|[844cd0c · Check the answer and identify the process being measured](035-844cd0c2a7fa.md)|`844cd0c2a7fa3ca06b3ee04129a63f6cafc1f163`|
|36|[b5a4d96 · Measure overhead by keeping each pair together](036-b5a4d96072ee.md)|`b5a4d96072ee00f541499e5bda84c3f95808c3fb`|
|37|[bac86b8 · Turn a percentile into a pass or failure](037-bac86b8ec0a3.md)|`bac86b8ec0a3b3423681c58a4d077d36b87fa0e7`|

## Closing gaps and publishing results

|No.|Chapter|Commit|
|---:|---|---|
|38|[68636b8 · When the policy itself contains a typo](038-68636b84cbeb.md)|`68636b84cbeb905a16851d6c75ff77a6b91dacdd`|
|39|[0945e8d · Why a valid token can still lose permissions](039-0945e8d9ed40.md)|`0945e8d9ed40aeb4a62fdb64137c02916cc9aec8`|
|40|[798857c · Generate variations while keeping the right answer known](040-798857c2eac9.md)|`798857c2eac9f69b698bedbae982771a094c3ceb`|
|41|[581a89a · Make one exit code answer two questions](041-581a89a11ca3.md)|`581a89a11ca336bd2b47156faa22830e3a03fcee`|
|42|[073ab5b · Can the published claim be reconstructed?](042-073ab5b0f8bd.md)|`073ab5b0f8bd6c9bbce9891c55e2090275e20883`|
