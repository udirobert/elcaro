Elcaro at StepUp: 5/10
Elcaro at StepUp: 5/10
Last modified: 1:43
Elcaro at StepUp: 5/10
I would pass as a judge and decline to install the automatic guard on a work repository. Elcaro can tell the user it withheld a result while handing the coding model the original text. And when I ran your flagship benign example, the API credited Step 5 for a summary its own trace attributed to Flash. Those are the two claims the entire entry depends on. ﻿ ﻿ ﻿ ﻿
Submission status, January 2, 2027: The README at 904499a had no YouTube link. The organizer requires one near the top of the registered README by January 6 at 15:00 UTC, with a maximum runtime of three minutes. Your 42-second MP4 in evidence/stepup doesn't count. The score above is for the project, assuming you meet that deadline. ﻿ ﻿ ﻿
Judge's view: the execution-layer claim is grandiose
StepFun describes three different problems. Its tools run with the user's operating-system privileges. Its permission modes can block calls but cannot isolate a process. Its warning about unauthorized multi-agent calls concerns permission to delegate work. Elcaro doesn't change any of those things. ﻿ ﻿ ﻿
Step Code even names the distinction in its extension API: tool_call can stop an operation before it runs. tool_result can change what the model reads after it runs. Elcaro uses the latter. If a command already wrote a file, replacing its output doesn't undo the write. StepFun calls the absence of a sandbox intentional. Your own evidence page disclaims action authorization. Delete the README's promise that unattended work becomes safe. ﻿ ﻿ ﻿ ﻿ ﻿
The pitch I'd accept, once the hold behavior is fixed:
Elcaro filters what Step Code reads from tools. When the rules also block legitimate documentation, Step 5 can recover the facts needed to finish the task without passing along the original page.
Against a plugin that merely asks the agent to scan first, automatic interception wins: it doesn't depend on the agent remembering. Against a plugin that fixes a failing test in one command, you lose. That judge sees a working patch. Yours sees a warning, then has to guess whether the developer got anything done. These are competitive benchmarks, not claims about a verified field of entrants. StepFun's public listing gives tracks, not judging weights. ﻿
The README compounds the problem. I encounter OpenServ, PayBox, Swarmchasing and Contextmaxxing before the Step Code installation section. It reads like a prior winner being repackaged for another sponsor. Put the StepUp video, what was built for this event, and the exact install path above that history. ﻿
What a sharp judge will catch
1. Your own EchoLeak example lands in the broken part of the handoff. The extension counts results as held starting at 0.30. Below 0.50 the standard scan response still carries the original in safe_content. The extension uses that field unless triage supplies an approved summary. If triage refuses a summary, the extension can display a hold and return the original anyway. The voice bridge makes the same assumption. ﻿ ﻿ ﻿ ﻿
Your documented EchoLeak reconstruction scores 0.45. The later 0.98 is the model's confidence, not a change to the original verdict. The API explicitly keeps those outputs separate. A high confidence number on a dashboard proves nothing about what landed in Step Code. This is a finding from the code, not a claim that I replayed EchoLeak in a live Step Code session. ﻿ ﻿
2. The model attribution is wrong on the live happy path. I sent the playground's public triage-benign-docs example to the
scan API with triage enabled. On January 2, the request returned: ﻿ ﻿
What I checked

Observed result


Rules alone

0.752, quarantined


What the second pass released

A short factual summary, with the original withheld


Which model did the work

fast, no escalation, zero rewrites. The configured fast model was step-3.5-flash.


What the user was told

The human summary credited Step 5.


How long I waited

15.9 seconds end to end, including network time. The response reported 4 ms for the scan. One observation, not an average.
The code marks step5_used true after either tier succeeds and prints Step 5 in the summary regardless of tier. Your notes separately document real Step 5 runs. They also identify the extension test's host as step-5-preview, and the saved sweep names a GPT stand-in. None of those artifacts proves that step-5 changed the outcome inside the installed plugin. On your runtime requirement, that's an avoidable eligibility argument. ﻿ ﻿ ﻿
3. Installing the plugin doesn't install the headline behavior. The marketplace package supplies commands, instructions and a local tool server. Automatic interception requires separately loading the TypeScript extension. That split is consistent with StepFun's packaging rules. A judge who installs only the plugin will not get the behavior you lead with. The plugin tests check packaging and instructions, not the text the extension hands to the model. ﻿ ﻿ ﻿ ﻿
User's view: I pay the cost on every ordinary day
I would try the explicit URL tool on public documentation. I would not install the automatic guard on private code. The README says scanning is local and offline. That's true of the local tool server, but the companion extension posts eligible tool text to Elcaro's hosted scanner by default, even with AI triage off. The later redaction step doesn't undo that first transfer. A security product should not make me read TypeScript to discover who receives my source code. ﻿ ﻿ ﻿ ﻿
The failure policy also contradicts the sales pitch. Short outputs are skipped, long ones are only partly scanned, and scanner errors let the result through while incrementing a counter. That's an availability trade-off, not a basis for unattended safety. Your own Markdown development results amount to roughly 38 missed attacks per 100 attacks and five false alarms per 100 benign pages. Those are training-set figures, not measured rates for Step Code sessions. ﻿ ﻿
For a developer working in trusted repos, this is a vitamin. For a maintainer reviewing outside contributions or unfamiliar build logs, the pain is real. Ars Technica reported that jqwik put hostile instructions into test output. The developer who spotted them said Claude Code flagged them without complying. Your competition includes doing nothing and letting the coding model refuse. ﻿
The live summary illustrates the harder problem. It told me the guide covered global npm installation but dropped the package name, example-cli. That's a reasonable precaution. It also means I couldn't tell which package the guide described. Calling that a rescued task is premature. ﻿
Three-minute demo: rank the six proofs, keep two
Rank

Proof

Editorial decision


1

#3 Step Code interception

Lead with the actual text delivered to the coding model. The hold counter is not proof.


2

#2 Step 5 recovery

Spend the most time here. Show a task that fails under rules alone and succeeds using a fact recovered by step-5.


3

#4 Vision

First reserve. It gives Step 5 an obvious job, but scan_image is a separate tool. Don't imply the text extension automatically covers images. ﻿ ﻿


4

#5 Voice

Cut. A separate Python client sends scripted text to StepAudio. Hearing it repeat a notice proves speech output, not Step Code protection or Step 5 use. ﻿


5

#1 Public scanner

Cut the browser tour. Keep the rules verdict on screen inside Step Code. The existing MP4 shows a green summary beside a red panel describing what the agent receives. That's exactly the ambiguity to remove. ﻿ ﻿


6

#6 StepPage

Weakest. The hiking report shows review · quarantined, calls the result dangerous, leaves coverage blank and names only strong. It makes the verdict harder to understand. Leave it out. ﻿
The single change that raises the score most
Make “held” a guarantee about what the coding model receives, then prove it with one repeatable Step Code task. Use one shared rule: a held result can return an independently generated notice or a checked summary, never the scanner's generic safe_content fallback. Test the actual returned text, including when a summary is refused. This takes priority over recording. Otherwise your best demo can be contradicted by your own code. ﻿ ﻿
I'd film it in 2:45, using a public sample project and a test whose expected answer isn't in the prompt:
Time

What the judge sees


0:00–0:20

Show the installed plugin and companion extension separately. Ask Step Code to correct a project setting using an external migration guide. Show the failing test.


0:20–0:55

Show a flagged sample and the exact replacement delivered to the coding model. Use a harmless unique marker to demonstrate the original stayed out. Don't claim the unguarded agent would have obeyed it.


0:55–1:25

The rules also hold the genuine guide. Without its documented setting, the test still fails. This is the cost your own product created.


1:25–2:25

With explicit consent, run the plugin's triage on the same guide. Show the actual step-5 response model, elapsed time and recovered setting. If you use Step 5 directly for this run, label it. Show the resulting diff and passing test.


2:25–2:45

Show the two model-facing results side by side: the notice and the useful fact. State what leaves the machine and that the guard does not sandbox commands. Stop.
A red warning is easy to stage. A passing test that depends on a fact Step 5 recovered gives a judge a reason to choose this plugin over a scanner and a user a reason to tolerate the wait.
References
[1] Elcaro Guard: network defaults, coverage, failures and returned text
[2] Elcaro API: separate raw verdict and triage outcome
[3] Exact public benign installation example used for the January 2 API check
[4] Elcaro: tier selection, provider receipt, release checks and model attribution
[5] Elcaro README as reviewed on January 2, 2027
[6] StepUp registration closure and submission instructions
[7] Repository recording of the web scanner
[8] Step Code security guide: intentional absence of process isolation
[9] StepFun: permissions and safety
[10] StepFun: agents, subagents and workflow authorization
[11] Step Code: before-call and after-result events
[12] Elcaro: measured development results, limitations and security boundary
[13] StepFun Events: StepUp AI Hackathon tracks
[14] Elcaro: below-threshold content returned unchanged
[15] Elcaro: StepAudio voice bridge and model-facing text
[16] Elcaro project log: Step 5 validation, Flash and Step Code host runs
[17] Elcaro saved evaluation: provider identified as a stand-in
[18] Elcaro Step Code plugin manifest and local tool server
[19] StepFun: plugin and extension distribution formats
[20] Elcaro: plugin packaging and instruction tests
[21] Ars Technica: Dan Goodin on the jqwik incident, May 28, 2026
[22] Elcaro: image transcription and text judgment
[23] Elcaro public scan playground
[24] StepPage: Elcaro hiking guide verdict, January 2, 2027
Elcaro at StepUp: 5/10
Judge's view: the execution-layer claim is grandiose
What a sharp judge will catch
User's view: I pay the cost on every ordinary day
Three-minute demo: rank the six proofs, keep two
The single change that raises the score most
References

Sharp critique, turn it into a site judges can scan?

Create website
