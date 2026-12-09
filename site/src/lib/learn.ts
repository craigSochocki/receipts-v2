// The Learn hub's content (READ_THE_FLOOR.md, build step 1): three tracks, each an eight-level ladder
// with one new idea per level. The Floor track carries full text for the shared levels, the House path
// and the shared last level; the Senate path and the other two tracks ship as labeled outlines until
// their own build steps land. Content lives here, not in the pages, so every track renders the same way.

export interface LearnLevel {
  n: number;
  name: string;
  idea: string;
  body?: string;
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

export const floorSharedLevels: LearnLevel[] = [
  {
    n: 1,
    name: 'Toddler',
    idea: 'A big group needs rules, and different people make, enforce, and interpret them.',
    body: 'Three hundred million people cannot all run the country at once, so the work is split three ways. One group writes the rules, one group carries them out, and one group settles arguments about what the rules mean. Those are the legislative, executive, and judicial branches.',
  },
  {
    n: 2,
    name: 'Kindergartner',
    idea: 'Like a classroom: one group writes the rules, one runs the day, one settles disputes. Nobody does all three.',
    body: 'When you see a headline, ask which job is on screen. Congress writes laws. The President and the agencies run them day to day. The courts decide fights about them. A fight between branches is not a breakdown; the split is the design.',
  },
  {
    n: 3,
    name: 'Primary school',
    idea: 'The federal government does the jobs too big for one state. The Constitution is its written plan. A bill is a written idea for a law.',
    body: 'Almost everything on the floor starts as a bill: a written proposal with a number, like H.R. 1 in the House or S. 1 in the Senate. A bill is not a law. It is an idea that has to survive a long path, in both chambers, word for word, before the President can sign it.',
  },
  {
    n: 4,
    name: 'Middle school',
    idea: 'Congress is two chambers with different designs. A bill must pass both, word for word.',
    body: 'The House has 435 members, elected every two years, sized by population: it is built to react fast. The Senate has 100 members, two per state, elected for six years: it is built to slow things down. The same bill is debated twice, differently, and the two chambers must agree on identical text.',
  },
  {
    n: 5,
    name: 'High school',
    idea: 'Committees do most of the work before the floor. The floor is the formal, public part.',
    body: 'Most bills die quietly in committee and never reach the floor at all. What reaches the floor gets controlled debate, possible amendments, motions, and recorded votes. If both chambers pass it, the President signs it or vetoes it, and Congress can override a veto with two-thirds of both chambers.',
  },
];

export const floorHouseLevels: LearnLevel[] = [
  {
    n: 6,
    name: 'College — the House',
    idea: 'The three reading questions, House answers: the majority controls the floor through a rule set before debate begins.',
    body: 'Before a big bill is debated, the Rules Committee writes a rule for that bill: how long debate lasts, which amendments may be offered. The House votes on the rule first. So in the House, ask: what stage are we in, who controls what happens next (the majority, through the rule), and is this vote the real decision? Often the vote on the rule decides the bill, and the later passage vote is the formality.',
  },
  {
    n: 7,
    name: 'Graduate — the House',
    idea: 'The kill votes have names: the previous question, tabling, and the motion to recommit.',
    body: 'A vote for the previous question ends debate and blocks amendments; voting it down is the minority\u2019s one real shot to change the bill. A motion to table kills whatever it is aimed at, with no debate. A motion to recommit sends the bill back to committee, usually to die. Fast-track bills under suspension of the rules need two-thirds and get no amendments. When a bill dies in the House, it usually dies on one of these votes, not on passage.',
  },
];

export const floorSharedFinalLevel: LearnLevel = {
  n: 8,
  name: 'Expert',
  idea: 'Read a floor day the way a staffer does — and know what the record cannot show.',
  body: 'The expert tools: reconciliation in the Senate (51 votes, budget bills only), discharge petitions that pry a bill out of a House committee, veto-override sequencing, and unanimous-consent agreements in the Senate that move legislation without a single recorded vote. The specialists still argue about whether the filibuster is design or accident, and whether power sits with leaders or committees. What no level gives you: motives. The record shows what was done, in the open, on the record. That is what this site holds people to.',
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
  term: string;
  plain: string;
}

export const floorGlossary: GlossaryTerm[] = [
  { term: 'Bill', plain: 'A written idea for a law, numbered in the chamber where it starts (H.R. in the House, S. in the Senate). Not a law until both chambers pass the same text and the President signs it, or a veto is overridden.' },
  { term: 'Rule (for a bill)', plain: 'In the House, the instructions for one bill\u2019s debate — how long, and which amendments are allowed — written by the Rules Committee and voted on before debate starts.' },
  { term: 'Previous question', plain: 'The House motion to end debate now. Passing it locks the bill as it stands; defeating it is the minority\u2019s chance to offer a change.' },
  { term: 'Motion to table', plain: 'A motion to set something aside for good, with no debate. Whatever it targets — a bill, an amendment, an appeal — is dead if the motion passes.' },
  { term: 'Motion to recommit', plain: 'A motion to send a bill back to its committee. In the House it is usually the minority\u2019s last move before passage, and usually kills the bill.' },
  { term: 'Cloture', plain: 'The Senate vote to end debate. It takes 60 of 100 senators. Most big Senate bills live or die here, because passage itself needs only a majority of those voting.' },
  { term: 'Unanimous consent', plain: 'The Senate\u2019s everyday shortcut: something is agreed with no vote, because no senator objects. One objection stops it.' },
  { term: 'Quorum call', plain: 'A roll call to check that enough members are present. On the floor it is usually a pause while deals are worked out off the floor, not a real count.' },
  { term: 'Suspension of the rules', plain: 'The House fast track: limited debate, no amendments, and two-thirds must vote yes. Used for bills leadership expects to be uncontroversial.' },
  { term: 'Procedural vote', plain: 'A vote about how, when, or whether a bill is debated and decided — the rule, the previous question, cloture, tabling — rather than a vote on whether the bill itself should become law.' },
  { term: 'Conference report', plain: 'The compromise text two chambers agree on after passing different versions of a bill. It gets one up-or-down vote in each chamber, with no amendments.' },
  { term: 'Reconciliation', plain: 'A Senate budget process that skips the filibuster: debate is limited and 51 votes pass the bill. Only for bills that change taxes, spending, or the debt limit.' },
];
