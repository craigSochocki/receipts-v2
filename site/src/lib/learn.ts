import { glossaryEntries } from './term-matcher';

// The Learn hub's content (READ_THE_FLOOR.md): three tracks, each an eight-level ladder with one new
// idea per level. The Floor track is complete: full text for the shared levels, both chamber paths and
// the shared last level. The other two tracks ship as labeled outlines until their own build steps
// land. Content lives here, not in the pages, so every track renders the same way.

export interface LearnLevel {
  n: number;
  name: string;
  idea: string;
  body?: string;
  tryIt?: TryIt;
}

export interface LearnTrack {
  slug: string;
  title: string;
  question: string;
  throughLine: string;
  status: 'built' | 'outline';
}

export const tracks: LearnTrack[] = [
  {
    slug: 'floor',
    title: 'Read the Floor',
    question: 'What is actually happening on the House or Senate floor?',
    throughLine: 'Power is split on purpose, so an outcome requires different actors to agree — and procedure is where that agreement is won, lost, or hidden.',
    status: 'built',
  },
  {
    slug: 'elections',
    title: 'How Elections Work',
    question: 'How does someone get on the ballot, get picked, and get seated?',
    throughLine: 'An election is a sequence of filters — who can run, who can vote in each round, and who counts — and each filter changes who wins before a single general-election vote is cast.',
    status: 'outline',
  },
  {
    slug: 'money',
    title: 'How the Money Works',
    question: 'What kind of money is this, and how did it move?',
    throughLine: 'Money types are different things. They move through different legal channels with different limits and different disclosure, and blending them is how the record gets hidden.',
    status: 'outline',
  },
];

export interface TryIt {
  prompt: string;
  options: string[];
  answer: number;
  explain: string;
  sourceLabel: string;
  sourceUrl: string;
}

export const floorSharedLevels: LearnLevel[] = [
  {
    n: 1,
    name: 'Toddler',
    idea: 'A big group needs rules, and different people make, enforce, and interpret them.',
    body: 'Three hundred million people cannot all run the country at once, so the work is split three ways. One group writes the rules, one group carries them out, and one group settles arguments about what the rules mean. Nobody holds all three jobs at once. That split is the whole design, and everything else in this track is detail added to it.',
  },
  {
    n: 2,
    name: 'Kindergartner',
    idea: 'Like a classroom: one group writes the rules, one runs the day, one settles disputes. Nobody does all three.',
    body: 'The three groups have names now. Congress writes the laws. The President and the agencies run them day to day. The courts settle fights about them. When you see a headline, ask which job is on screen: writing, running, or settling. A fight between the branches is not the system breaking. The split is meant to produce friction, and the friction is the point. One thing to unlearn early: the President is not the boss of the other two \u2014 he runs the laws Congress writes, and Congress can override his veto, control the money, and investigate how those laws are run.',
  },
  {
    n: 3,
    name: 'Primary school',
    idea: 'The federal government does the jobs too big for one state. The Constitution is its written plan. A bill is a written idea for a law.',
    body: 'Some jobs are too big for one state — an army, money, trade between states — so the Constitution hands them to the federal government and writes down who does what. Inside Congress, almost everything starts as a bill: a written proposal with a number, like H.R. 1 in the House or S. 1 in the Senate. A bill is not a law. It is an idea that has to survive a long path, in both chambers \u2014 a chamber is one house of Congress, the House or the Senate \u2014 word for word, and then get the President\u2019s signature. Most bills never make it. Knowing where a bill sits on that path is most of reading the floor \u2014 the floor being the room where a whole chamber meets, debates, and votes.',
  },
  {
    n: 4,
    name: 'Middle school',
    idea: 'Congress is two chambers with different designs. A bill must pass both, word for word.',
    body: 'The House has 435 members, sized by population, elected every two years: it is built to react fast to public opinion. The Senate has 100 members, two per state no matter the state\u2019s size, elected for six years: it is built to slow things down. So the same bill gets debated twice, under different rules, by people answering to different clocks. And the two chambers must agree on identical text. If the Senate changes one word, the House has to vote again on the changed version. There is no averaging the two texts together.',
    tryIt: {
      prompt: 'Real record: the House passed H.R. 1 on May 22, 2025 (215\u2013214). The Senate passed it on July 1 \u2014 but with changes (50\u201350). Can the bill go to the President now?',
      options: ['Yes \u2014 both chambers passed it', 'No \u2014 the House must pass the Senate\u2019s exact text first'],
      answer: 1,
      explain: 'Both chambers must pass the same words. The House voted again on July 3 and agreed to the Senate\u2019s version (a motion to concur in the Senate amendment), 218\u2013214. Only then could the bill be signed.',
      sourceLabel: 'H.R. 1 roll calls, this site\u2019s published record',
      sourceUrl: '/receipts/votes',
    },
  },
  {
    n: 5,
    name: 'High school',
    idea: 'Committees do most of the work before the floor. The floor is the formal, public part.',
    body: 'A bill\u2019s real life happens in committee: hearings, expert testimony, line-by-line editing, and a vote on whether it deserves the floor at all. Most bills die there, quietly, and are never heard of again. How a survivor gets from committee to a vote differs by chamber. In the House, the Rules Committee writes a rule for the bill \u2014 how long debate lasts, which amendments are allowed \u2014 and the full House votes on that rule before debate begins. In the Senate there is no rules gate: the majority leader brings a reported bill up, usually by unanimous consent, an agreement no senator objects to. What survives reaches the floor, which is the formal and public part: time-limited debate, a controlled set of amendments, procedural motions, and recorded votes that put every member on the record by name. If both chambers pass the same text, the President can sign it into law or veto it. A veto is not quite the end: two-thirds of those present in each chamber can override it and make the bill law anyway. So the floor is not where most of the work happens — it is where the work becomes visible, and countable.',
  },
];

export const floorHouseLevels: LearnLevel[] = [
  {
    n: 6,
    name: 'College \u2014 the House',
    idea: 'The three reading questions, House answers: the majority controls the floor through a rule set before debate begins.',
    body: 'Here is the tool this whole track builds toward. Watching any floor action, ask three questions. What stage are we in — debate, amendments, a procedural vote, final passage, or a pause? Who controls what happens next? And is this vote the real decision? In the House, the answers run through one device: the rule. Before a big bill is debated, the Rules Committee writes instructions for that bill alone — how long debate lasts, which amendments may be offered, in what order. The full House votes on that rule before debate starts, and the majority almost always wins it. That means the outcome is substantially shaped before a single speech about the bill itself. Most floor speeches are made for the record and the cameras, not to persuade anyone in the room; the persuasion, and the counting, happened earlier and elsewhere.',
    tryIt: {
      prompt: 'Real record, May 22, 2025, the morning H.R. 1 reached the floor. Four votes, in order: the previous question on the rule, 213\u2013211; the rule itself, 217\u2013212; a motion to send the bill back to committee, failed; final passage, 215\u2013214. Which vote, if it had gone the other way, would have let the minority change the bill?',
      options: ['Final passage', 'The previous question', 'The rule itself'],
      answer: 1,
      explain: 'Ordering the previous question ends debate on the rule and locks it as written. Defeating it is the minority\u2019s one real opening: the member who defeats it controls the floor next and can offer a different rule. In practice the majority has not lost a previous-question vote on a rule in decades \u2014 it is a party-discipline test, and the margin is the news. Passage going the other way would only have killed the bill as it stood.',
      sourceLabel: 'House Clerk roll call 141, May 22, 2025',
      sourceUrl: 'https://clerk.house.gov/evs/2025/roll141.xml',
    },
  },
  {
    n: 7,
    name: 'Graduate \u2014 the House',
    idea: 'The kill votes have names: the previous question, tabling, and the motion to recommit.',
    body: 'You met the previous question at Level 6: it ends debate, and its defeat is the minority\u2019s only lever. Two more motions do most of the quiet killing. A motion to table sets whatever it targets aside for good, with no debate and no appeal — but in the House it is rare; tabling is the Senate majority leader\u2019s routine kill weapon, aimed at amendments and bills alike, and whatever it hits is gone. A motion to recommit, offered just before passage, sends the bill back to its committee. Under the House\u2019s current rules it is the minority\u2019s last move, and when it passes the bill is usually finished, because the committee has no deadline to send it back. That kill power is recent: until the 117th Congress changed the rules in 2021, a recommit carried instructions that rewrote part of the bill on the spot — it was the minority\u2019s last amendment, not a kill shot. There is also a fast lane: suspension of the rules, for bills leadership expects nobody to fight — forty minutes of debate, no amendments, and two-thirds must vote yes. Put together, this is why the passage vote is so often the least interesting vote of the day. By the time a bill reaches passage, the rule has fixed the terms, the previous question has locked them, and tabling and recommittal have cleared the alternatives. When a House bill dies, look for its name on one of these votes, not on passage.',
    tryIt: {
      prompt: 'Real record, same day: the motion to recommit H.R. 1 \u2014 the minority\u2019s move to send it back to committee \u2014 failed, 212\u2013216. If it had passed, what would most likely have happened to the bill?',
      options: ['It becomes law anyway, a day later', 'It goes back to committee, and usually dies there', 'It goes straight to the Senate'],
      answer: 1,
      explain: 'Recommittal returns the bill to its committee with no deadline to act on it again. Passage followed minutes later precisely because the motion failed.',
      sourceLabel: 'House Clerk roll call 144, May 22, 2025',
      sourceUrl: 'https://clerk.house.gov/evs/2025/roll144.xml',
    },
  },
];

export const floorSenateLevels: LearnLevel[] = [
  {
    n: 6,
    name: 'College \u2014 the Senate',
    idea: 'The three reading questions, Senate answers: nobody controls the floor for long, because ending debate takes 60 votes.',
    body: 'Run the same three questions here and the answers invert. What stage are we in? Hard to say by watching, because the Senate\u2019s real schedule is set by unanimous-consent agreements \u2014 deals, struck off the floor, that fix what happens and when. Who controls what happens next? Potentially everyone: any single senator can object to a shortcut, and debate on most measures has no built-in end. Which brings the third question: is this vote the real decision? In the Senate the decisive vote is usually cloture, the motion to end debate, and it needs three-fifths of the Senate \u2014 60 of 100 \u2014 not a simple majority. Passage itself needs only a majority of those voting \u2014 and the Vice President is part of that math: a tie is not a majority, so a 50\u201350 vote fails unless the Vice President breaks it for the bill. So a bill can be more popular than not and still never reach a passage vote. When you watch the Senate, watch the cloture votes; the speeches around them are weather. One warning on this level\u2019s record: H.R. 1 traveled under reconciliation, a special budget process exempt from the 60-vote cloture test, which is how it could pass 50\u201350. That shortcut is the exception, not the rule \u2014 most bills face the wall above, and Level 08 exists because the shortcut does.',
    tryIt: {
      prompt: 'Real record, October 1, 2025: the Senate votes on cloture \u2014 ending debate \u2014 on the motion to take up H.R. 5371, the bill keeping the government funded. The count is 55 yes, 45 no. Did the motion pass?',
      options: ['Yes \u2014 more senators voted for it than against', 'No \u2014 cloture needs 60, so the bill could not move forward'],
      answer: 1,
      explain: 'Cloture requires three-fifths of the Senate, 60 votes. A 55\u201345 majority was not enough, the motion was rejected, and the funding bill stayed stuck \u2014 one reason the shutdown that began that day lasted as long as it did.',
      sourceLabel: 'Senate roll call 537, October 1, 2025',
      sourceUrl: 'https://www.senate.gov/legislative/LIS/roll_call_votes/vote1191/vote_119_1_00537.xml',
    },
  },
  {
    n: 7,
    name: 'Graduate \u2014 the Senate',
    idea: 'Amendments grow on a tree, quorum calls are pauses, and one objection can stop the room.',
    body: 'The filibuster first, because this whole level hangs on it. A filibuster is a delay: senators talk, or threaten to talk, to keep a measure from reaching a vote. The movie version \u2014 one senator holding the floor for hours \u2014 is mostly gone; today the filibuster is silent, and it works through arithmetic: ending debate takes 60 votes for cloture, so 41 senators can stop a bill without saying a word. Senate amendments follow a structure insiders call the amendment tree: a set of slots \u2014 an amendment, an amendment to that amendment, a substitute, and so on \u2014 and whoever fills the slots controls what can be offered. A leader who fills the tree has, in practice, banned everyone else\u2019s amendments without ever voting an amendment down. Watch for the other tells. A quorum call, nominally a check that enough senators are present, is usually a pause while a deal is negotiated off the floor; the clerk reads the roll very slowly, and nobody is expected to answer. A hold is a single senator\u2019s notice that they will object to unanimous consent \u2014 informal, sometimes anonymous, and enough to make a leader schedule around a bill rather than through the objection. And after cloture finally succeeds, the rules allow up to thirty more hours of consideration, which a determined minority can spend simply to make everything slower. The Senate runs on consent and exhaustion as much as on votes.',
  },
];

export const floorSharedFinalLevel: LearnLevel = {
  n: 8,
  name: 'Expert',
  idea: 'Read a floor day the way a staffer does \u2014 and know what the record cannot show.',
  body: 'The expert tools are workarounds to everything above. In the Senate, reconciliation lets a budget bill pass with a majority of those voting \u2014 the Vice President breaks a tie \u2014 and limited debate, which is why so much major law now travels inside budget bills. In the House, a discharge petition — 218 signatures, public — can pry a bill out of a committee that refuses to move it, and the threat of one sometimes moves the bill by itself. Veto overrides are sequenced theater as often as substance: everyone counts to two-thirds of those present before the vote is called. And in the Senate, the most powerful instrument leaves no trace at all: the unanimous-consent agreement, which sets the terms of debate by nobody objecting. Specialists still argue, honestly, about whether the filibuster is the Senate\u2019s design or its accident, and whether real power has moved from committees to party leaders. What no level of this track can give you is motive. The record shows what was done, by whom, in the open. That is exactly what this site holds people to — no more, and no less.',
};

export const electionsOutline: LearnLevel[] = [
  { n: 1, name: 'Toddler', idea: 'A group picks its helpers by voting.' },
  { n: 2, name: 'Kindergartner', idea: 'Everyone suggests, the group narrows it down, then everyone chooses.' },
  { n: 3, name: 'Primary school', idea: 'There are two votes, not one: a primary picks each party\u2019s candidate, a general election picks the winner. A cycle is one full round, every two years.' },
  { n: 4, name: 'Middle school', idea: 'The map is the election: districts, states, terms and staggered classes. Incumbent, challenger, open seat.' },
  { n: 5, name: 'High school', idea: 'The filters before the filters: ballot access, filing deadlines, primary types, runoffs, and certification.' },
  { n: 6, name: 'College', idea: 'The reading questions for elections: What round is this? Who was allowed to vote in it? Is this result certified, called, or inferred?' },
  { n: 7, name: 'Graduate', idea: 'The machinery this site joins on: elections, races, results, and why a name on a ballot is not a person until it is matched.' },
  { n: 8, name: 'Expert', idea: 'Where specialists argue: primary electorates, gerrymandering\u2019s limits, and what a result can and cannot prove.' },
];

export const moneyOutline: LearnLevel[] = [
  { n: 1, name: 'Toddler', idea: 'Running a group costs things, and people give to help.' },
  { n: 2, name: 'Kindergartner', idea: 'Small gifts from many classmates are a different thing from one rich uncle paying for everything.' },
  { n: 3, name: 'Primary school', idea: 'Candidates raise money and spend it, and they must report it to the FEC. A filing is the receipt.' },
  { n: 4, name: 'Middle school', idea: 'The channels are separate: money to the candidate, money to a PAC, money spent about a candidate by outsiders.' },
  { n: 5, name: 'High school', idea: 'Limits and disclosure differ by channel: capped contributions, unlimited super PAC spending, and dark money.' },
  { n: 6, name: 'College', idea: 'The reading questions for money: Whose money is this, originally? Which channel did it move through? Was it spent for, against, or given to?' },
  { n: 7, name: 'Graduate', idea: 'The structures: earmarking and conduits, joint fundraising, transfers, bundlers, leadership PACs, and lobbying filings.' },
  { n: 8, name: 'Expert', idea: 'The hiding places: front groups, the Form 990 hop past FEC disclosure, and what filings structurally cannot show.' },
];

export interface GlossaryTerm {
  id: string;
  term: string;
  plain: string;
}

// The Floor track's glossary comes from the one glossary data file (term-matcher.ts): every entry that
// belongs to a level or a chamber. The glossary page renders this list.
export const floorGlossary: GlossaryTerm[] = glossaryEntries
  .filter((entry) => entry.level !== undefined || entry.chamber !== undefined)
  .map((entry) => ({ id: entry.id, term: entry.term, plain: entry.plain }));

// Level pages (the design plan's sections 3 and 5): each written Floor level gets its own route under
// /receipts/app/learn/floor/<slug>. Titles are the plan's final names (section 9). The record block
// carries the hand-picked record where one is already verified; levels whose content rework is still
// ahead (chunk 6) carry no record and the template labels the block PLACEHOLDER. The Senate pages
// (06s, 07s) join this list when their PLACEHOLDER copy is drafted (chunk 9).
// A level's visual (the design plan's section 10a): every level gets at least one, built only from
// the shared kit. Dots visuals name their H.R. 1 vote set (lib/hr1.ts) and start hidden; the guess
// reveals them.
export type LevelVisual =
  | { kind: 'bill-path'; steps?: string[]; at: number; skip?: number; note?: string }
  | { kind: 'dots'; source: string; threshold: 'majority' | 'two-thirds' | 'sixty'; outcome: string; label: string; note?: string }
  | { kind: 'dots-pair'; sources: [string, string]; threshold: 'majority' | 'two-thirds' | 'sixty'; outcome: string; note?: string }
  | { kind: 'dots-sequence'; sources: string[]; threshold: 'majority' | 'two-thirds' | 'sixty'; outcomes: string[]; pathAt: number; pathAdvanceTo: number };

export interface LevelPage {
  slug: string; // the route and the tick id's second half: 'floor/07h'
  code: string; // the header label: '07H'
  pass: 1 | 2 | 3; // the layered pass this level belongs to (Craig's walkthrough, Dec 9, 2026)
  title: string; // the plan's final topic name
  idea: string;
  body: string;
  record?: { lines: string[]; sourceLabel: string; sourceUrl: string };
  guess?: TryIt;
  visual?: LevelVisual;
  placeholder?: boolean; // draft copy Craig has not approved (the Senate pages, decision 11)
  next?: string; // slug of the next level page
}

const shared = (n: number): LearnLevel => floorSharedLevels.find((level) => level.n === n) as LearnLevel;
const house = (n: number): LearnLevel => floorHouseLevels.find((level) => level.n === n) as LearnLevel;

function senateLevel(n: number): LearnLevel {
  const level = floorSenateLevels.find((l) => l.n === n);
  if (level === undefined) throw new Error(`no Senate outline level ${n}`);
  return level;
}

function page(slug: string, code: string, pass: 1 | 2 | 3, title: string, level: LearnLevel, extra: Partial<LevelPage> = {}): LevelPage {
  return {
    slug,
    code,
    pass,
    title,
    idea: level.idea,
    body: level.body ?? '',
    guess: level.tryIt,
    ...extra,
  };
}

export const floorLevelPages: LevelPage[] = [
  page('01', '01', 1, 'Why rules exist', shared(1), { next: '02', visual: { kind: 'bill-path', steps: ['Make the rule', 'Enforce the rule', 'Interpret the rule'], at: 0 } }),
  page('02', '02', 1, 'Separate jobs', shared(2), { next: '03', visual: { kind: 'bill-path', steps: ['Make the rule', 'Enforce the rule', 'Interpret the rule'], at: 0, note: 'Three separate boxes on purpose: each branch can check the others, and none holds the whole job.' } }),
  page('03', '03', 1, 'Federal jobs and bills', shared(3), { next: '04', visual: { kind: 'bill-path', at: 0, note: 'Every bill starts here: introduced, given a number, and sent to committee. H.R. 1, this track\u2019s running example, started exactly here.' } }),
  page('04', '04', 1, 'Two chambers', shared(4), {
    next: '05',
    visual: { kind: 'dots-pair', sources: ['house-passage', 'senate-passage'], threshold: 'majority', outcome: 'PASSED', note: 'Both chambers passed H.R. 1 — but not the same words. The Senate changed the text, so the House had to pass the Senate\u2019s version before it could become law.' },
    record: {
      lines: [
        'H.R. 1, House passage, May 22, 2025: 215-214',
        'H.R. 1, Senate passage, July 1, 2025: 50-50, with changes',
        'H.R. 1, House agrees to the Senate text \u2014 a motion to concur in the Senate amendment \u2014 July 3, 2025: 218-214',
      ],
      sourceLabel: 'The votes screen',
      sourceUrl: '/receipts/votes',
    },
  }),
  page('05', '05', 2, 'Committees and the floor', shared(5), { next: '06h', visual: { kind: 'bill-path', at: 1, note: 'The committee step is where most bills quietly end; the marker sits there because that is where the work — and the stopping — happens.' } }),
  page('06h', '06H', 2, 'Reading the House floor', house(6), {
    next: '07h',
    visual: { kind: 'dots-sequence', sources: ['prev-question', 'rule', 'recommit', 'house-passage'], threshold: 'majority', outcomes: ['PASSED', 'PASSED', 'FAILED', 'PASSED'], pathAt: 2, pathAdvanceTo: 3 },
    record: {
      lines: [
        'H.R. 1, May 22, 2025, in order:',
        'Previous question on the rule: 213-211',
        'The rule agreed to: 217-212',
        'Motion to recommit: failed, 212-216',
        'Passage: 215-214',
        'Roll call 143 that day was a vote on an amendment; it is not part of this sequence.',
      ],
      sourceLabel: 'House Clerk roll calls 141, 142, 144, 145',
      sourceUrl: 'https://clerk.house.gov/evs/2025/roll141.xml',
    },
  }),
  page('07h', '07H', 2, 'Kill votes', house(7), {
    next: '08',
    visual: { kind: 'dots', source: 'recommit', threshold: 'majority', outcome: 'FAILED', label: 'The motion to recommit H.R. 1, May 22, 2025' },
    record: {
      lines: ['H.R. 1, motion to recommit, May 22, 2025: failed, 212-216'],
      sourceLabel: 'House Clerk roll call 144',
      sourceUrl: 'https://clerk.house.gov/evs/2025/roll144.xml',
    },
  }),
  page('08', '08', 3, 'Workarounds', floorSharedFinalLevel, { visual: { kind: 'bill-path', at: 3, skip: 1, note: 'One workaround drawn in: a discharge petition pulls a bill out of a committee that will not move it — the path jumps the committee step entirely.' } }),

  {
    slug: '06s', code: '06S', pass: 2, title: 'Reading the Senate floor',
    idea: senateLevel(6).idea, body: senateLevel(6).body ?? '', placeholder: true, next: '07s',
    record: {
      lines: ['H.R. 1 in the Senate, July 1, 2025: passed, 50–50, the Vice President breaking the tie, with the text changed.'],
      sourceLabel: 'Senate roll call 372',
      sourceUrl: 'https://www.senate.gov/legislative/LIS/roll_call_votes/vote1191/vote_119_1_00372.xml',
    },
    guess: {
      prompt: 'Real record, July 1, 2025: the Senate finishes voting on H.R. 1 and the count is 50 yes, 50 no. What happened to the bill?',
      options: ['It failed — a tie loses', 'It passed — the Vice President broke the tie for it'],
      answer: 1,
      explain: 'The Vice President votes when the Senate ties, and broke this one for passage. But the Senate had changed the text, so the bill was still not law: the House had to pass the Senate’s version, which it did on July 3, 218–214.',
      sourceLabel: 'Senate roll call 372, July 1, 2025',
      sourceUrl: 'https://www.senate.gov/legislative/LIS/roll_call_votes/vote1191/vote_119_1_00372.xml',
    },
    visual: { kind: 'dots', source: 'senate-passage', threshold: 'majority', outcome: 'PASSED', label: 'Senate passage of H.R. 1, July 1, 2025' },
  },
  {
    slug: '07s', code: '07S', pass: 2, title: 'The filibuster',
    idea: senateLevel(7).idea, body: senateLevel(7).body ?? '', placeholder: true, next: '08',
    record: {
      lines: ['Cloture on the motion to proceed to H.R. 5371 (continuing appropriations), October 1, 2025: rejected, 55–45 — the file itself notes a three-fifths majority was required.'],
      sourceLabel: 'Senate roll call 537',
      sourceUrl: 'https://www.senate.gov/legislative/LIS/roll_call_votes/vote1191/vote_119_1_00537.xml',
    },
    guess: senateLevel(6).tryIt,
    visual: { kind: 'dots', source: 'cloture-hr5371', threshold: 'sixty', outcome: 'REJECTED', label: 'Cloture on the motion to proceed to H.R. 5371, October 1, 2025' },
  },
];

// The track page's level list (the design plan's section 4): the written pages in order, with the
// Senate pair shown as PLACEHOLDER rows at the fork until chunk 9 drafts their pages.
export interface TrackRow {
  id: string; // the tick id: 'floor/07h'
  code: string;
  pass: 1 | 2 | 3;
  title: string;
  href?: string; // absent while the level's page does not exist yet
  placeholder?: boolean;
}

// The track is taught in layered passes (Craig's walkthrough, Dec 9, 2026): the same road three
// times, one layer of complexity at a time. Groupings derive from each level's `pass` field.
export const floorPasses: { n: 1 | 2 | 3; name: string }[] = [
  { n: 1, name: 'The simple road' },
  { n: 2, name: 'How each chamber shapes a bill' },
  { n: 3, name: 'Rules, pressure, and workarounds' },
];

export const floorTrackOrder: string[] = floorLevelPages.map((p) => `floor/${p.slug}`);

const rowFor = (slug: string): TrackRow => {
  const p = floorLevelPages.find((level) => level.slug === slug) as LevelPage;
  return {
    id: `floor/${p.slug}`,
    code: p.code,
    pass: p.pass,
    title: p.title,
    href: `/receipts/app/learn/floor/${p.slug}`,
    placeholder: p.placeholder,
  };
};

export const floorTrackRows: TrackRow[] = [
  ...floorLevelPages.slice(0, 5).map((p) => rowFor(p.slug)),
  rowFor('06h'),
  rowFor('07h'),
  rowFor('06s'),
  rowFor('07s'),
  rowFor('08'),
];
