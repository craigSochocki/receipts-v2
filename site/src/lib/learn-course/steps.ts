// The /learn course, step by step, ported from Craig's Learn prototype (claude.ai artifact
// 913e2c4c, version 1797050067-2ff2). Text is the prototype's; nothing here is a real figure.
// A step with `placeholder` stands in for a real-world moment the pipeline does not have yet and
// shows a visible PLACEHOLDER label. A step with `toy` is played in a React island (see toys.ts).
// Bodies are trusted constant markup: only <p>, <b> and the chamber colour spans.

export interface Step {
  n: number;
  h: string;
  body?: string;
  toy?: string;
  placeholder?: string;
}

const hou = (t: string) => `<span class="hou">${t}</span>`;
const sen = (t: string) => `<span class="sen">${t}</span>`;

const chapterOne: Step[] = [
  { n: 99, h: 'The federal government', body: '<p>The federal government is the national government for the whole country. Its laws apply in every state.</p>' },
  { n: 100, h: 'Three jobs', body: '<p>It has three jobs: write the laws, carry them out, and decide what they mean when people disagree.</p>' },
  { n: 101, h: 'Three branches', body: '<p>The federal government has three branches. Congress writes the laws. The president signs or vetoes them. The courts decide whether they fit the Constitution.</p>' },
  { n: 102, h: 'Inside each branch', body: "<p>The president leads the executive branch, with a vice president and 15 departments. The courts run from district courts up to the Supreme Court's 9 justices.</p><p>Congress, where laws are written, has two chambers.</p>" },
  { n: 990, h: 'The Capitol', body: `<p>Congress works in the U.S. Capitol, seen here from above. The ${hou('House')} meets in one wing, the ${sen('Senate')} in the other.</p>` },
  { n: 103, h: 'Two rooms', body: `<p>Congress has two rooms. The ${hou('House')} has 435 members, each chosen by one district. The ${sen('Senate')} has 100, two per state. A bill has to pass both.</p>` },
  { n: 104, h: 'The House: 435 members', body: `<p>Each dot is one member of the ${hou('House')}, chosen by one district. <span class="you">One of them represents you.</span></p>` },
  { n: 107, h: 'The Senate: 100 members', body: '<p>Every state sends two senators, whatever its size. Wyoming gets the same two votes as California.</p>' },
  { n: 105, h: 'Find your rep', toy: 'rep' },
  { n: 106, h: 'Seven questions', body: '<p>Learn answers seven questions a voter would ask, one chapter each. We start with the first: how Congress works.</p>' },
  { n: 111, h: 'What a bill is', body: '<p>A bill is a written idea for a law. Any member of Congress can introduce one.</p>' },
  { n: 108, h: 'A small room to learn in', body: "<p>That's a lot of dots. To learn how it works, we'll follow just 9 of them.</p><p>The rules are the same at full size.</p>" },
  { n: 112, h: 'What a committee does', body: '<p>Every bill goes first to a committee: a small group of members who work on that topic. They decide if it moves on. Most bills stop here.</p>' },
  { n: 113, h: 'What a vote needs', body: "<p>To pass, a bill needs more yes votes than no. That's a majority. In a room of 9, it takes 5.</p><p>Now try it yourself.</p>" },
  { n: 1, h: 'Pick your idea for a law', toy: 'bill' },
  { n: 2, h: 'Four stops to become law', body: '<p>Your bill has to clear every stop. Miss one and it dies there.</p><p>Committee, then the full room, then the other room, then the president.</p>' },
  { n: 3, h: 'Stop 1: the committee', toy: 'bill' },
  { n: 4, h: 'Stop 2: the room of 9', toy: 'bill' },
  { n: 5, h: 'Stop 3: the other room', body: '<p>The other room votes on your bill too. At this level, it passes.</p><p class="ph">Later levels make this a play step.</p>' },
  { n: 6, h: 'Stop 4: the president signs', body: '<p>The president signs it. Your idea is now a law.</p><p class="ph">Later levels add the veto.</p>' },
  { n: 7, h: 'Now it turns real', body: '<p>Most real bills never get this far. They die in committee, never voted on.</p>', placeholder: 'a real bill that died in committee goes here, with its name, its committee and the date.' },
  { n: 8, h: 'Your rep and that committee', body: '<p>Does your own rep sit on that committee?</p>', placeholder: "your rep's name and whether they hold a seat there, from their committee list." },
  { n: 9, h: 'Check: predict, then reveal', toy: 'bill' },
  { n: 121, h: 'Who the Speaker is', body: '<p>The Speaker runs the House. The party with the most seats picks them.</p>' },
  { n: 122, h: 'The Speaker picks what gets a vote', body: "<p>Hundreds of bills wait, but there's only so much time. The Speaker decides which ones get a vote at all.</p>" },
  { n: 10, h: 'Now you are the Speaker', body: '<p>The Speaker decides which bills get a vote at all. Your bill is in the pile, next to bills your own party wants.</p><p>There is time for only 3 votes this week.</p>' },
  { n: 11, h: 'Pick 3 bills from the pile', toy: 'speaker' },
  { n: 12, h: 'What happened to your bill', toy: 'speaker' },
  { n: 13, h: 'Now it turns real', body: '<p>Real bills with enough support have sat in the pile and never got a vote. It has happened under Speakers of both parties.</p>', placeholder: 'one such bill under a Democratic Speaker and one under a Republican Speaker, with names and dates.' },
  { n: 14, h: 'Your rep and the Speaker', body: "<p>Was your rep in the Speaker's party when those bills got no vote? A fact about seats, not a claim about why.</p>", placeholder: "your rep's name and party in each of those years." },
  { n: 15, h: 'Check: predict, then reveal', toy: 'speaker' },
  { n: 131, h: 'What a whip does', body: '<p>Each party has a whip. Their job is to count votes and keep their own party together.</p>' },
  { n: 132, h: 'Favors and pressure', body: '<p>To win a wavering member, a whip can offer a favor, like help for their district, or apply pressure, like a threat to their committee seat. Both cost something.</p><p>Now you are the whip.</p>' },
  { n: 16, h: 'Whip your bill', toy: 'whip' },
  { n: 17, h: 'Now it turns real', body: '<p>Real close votes turn on a few members who break from their party.</p>', placeholder: "a close real vote where a few members broke ranks, from both parties' history." },
  { n: 18, h: 'Your rep on that vote', body: '<p>How did your rep vote, and did they stay with their party?</p>', placeholder: "your rep's vote on that roll call." },
  { n: 19, h: 'Check: predict, then reveal', toy: 'whip' },
  { n: 141, h: 'Three pulls on every vote', body: '<p>Every member feels three pulls on a vote: the voters in their district, their party, and the donors who fund their campaign.</p>' },
  { n: 142, h: 'Each pull can push back', body: '<p>Go against a pull and it can cost you: unhappy voters, a party that turns on you, or donors who give less next time.</p><p>Now you are the member.</p>' },
  { n: 20, h: 'Cast your vote', toy: 'member' },
  { n: 21, h: 'Now it turns real', body: '<p>On real votes where district and party pulled opposite ways, members split in a pattern.</p>', placeholder: "a real vote, how members split, and how your rep voted. A pattern across many members, never one member's motives." },
  { n: 22, h: 'Check: predict, then reveal', toy: 'member' },
  { n: 151, h: 'Where campaign money comes from', body: '<p>Campaigns run on money from people and from groups called PACs. Every gift over $200 is filed in public, with a name.</p>' },
  { n: 152, h: 'Money shows access, not motive', body: "<p>A gift and a vote can line up. That's a match worth seeing, but it doesn't prove why someone voted.</p><p>Now follow one dollar.</p>" },
  { n: 23, h: 'Follow a dollar', toy: 'dollar' },
  { n: 24, h: 'Now it turns real', body: "<p>Here is a real dollar from your rep's own filings, traced to a real vote.</p>", placeholder: "one gift from your rep's FEC filings, the giver, and a vote it lines up with, each linked to its filing." },
  { n: 25, h: 'Check: predict, then reveal', toy: 'dollar' },
  { n: 160, h: 'The House floor', body: "<p>This is the House floor. Members sit in a half-circle facing the chair, where the Speaker or a stand-in runs the debate. Each side's bill manager speaks from a lectern.</p><p>Debate runs on a clock, and a few short motions keep it moving. Now read some.</p>" },
  { n: 161, h: 'Read the floor', toy: 'floor' },
  { n: 162, h: 'Check: predict, then reveal', toy: 'floor' },
  { n: 26, h: 'The core of Congress: done', body: "<p>You pushed a bill, ran the House, whipped the votes, cast one, and followed the money. That's the core of Congress.</p><p class=\"ph\">A returning reader sees this row of five marks and jumps back in where they stopped.</p>" },
  { n: 27, h: 'Going deeper: levels 2 to 7', body: "<p>Six more passes through the same five toys. Each pass adds one new rule to every toy, until you're working the full 435.</p>" },
];

// Levels 2 to 7 of chapter one: one new rule per toy per level. [rule, what it adds, the real moment
// still to come]. Real moments marked "to pick." are not chosen yet.
export const TOY_NAMES = ['Push a bill', 'Be the Speaker', 'Whip the votes', 'Be the member', 'Follow a dollar'];
export const TOY_SHORT = ['Bill', 'Speaker', 'Whip', 'Member', 'Dollar'];

export interface Level {
  title: string;
  intro: string;
  toys: [string, string, string][];
}

export const LEVELS: Level[] = [
  { title: 'The parts and steps', intro: 'Same five toys, with more of the real parts: the Senate votes for real, petitions, and members who change their minds.', toys: [
    ['the other room', 'Now the Senate votes for real, and you have to win it too. If it changes your bill, you pick which changes to keep, and the bill goes back to both rooms.', "a real bill the House and Senate passed in different versions, and your rep's vote on the final one."],
    ['discharge petitions', 'If enough members sign a petition, they can force a vote on a bill you skipped. You can call the vote first or try to talk signers out of it.', 'a real discharge petition, how many signed and what happened, and whether your rep signed.'],
    ['soft yeses', 'Some promised votes may flip. You can check a soft yes, but each check costs a favor.', 'a real vote where members switched while it was open, and whether your rep switched.'],
    ['a primary challenger', 'A fourth pull joins district, party and donors: the threat of a challenger from your own party.', "whether your rep has primary challengers filed now, with each one's money."],
    ['outside spending', 'A dollar can go to an outside group that runs ads for you or against your opponent, never touching the campaign.', 'outside spending for and against your rep in their last race, every filing one tap away.']] },
  { title: 'Rules and numbers', intro: 'The rules that decide who can change a bill, and the numbers each vote needs.', toys: [
    ['who can change it', 'Before the floor vote, a rule decides who may offer changes. A closed rule allows none.', 'to pick.'],
    ['floor rules', 'As Speaker you set those rules: how long the debate runs and which changes are allowed.', 'to pick.'],
    ['a rival whip', "The other party's whip works the same members you do.", 'to pick.'],
    ['your committee seat', 'Which committee you sit on shapes which bills you can move.', 'to pick.'],
    ['bundled gifts', 'Many gifts can be gathered and sent through one group, so they arrive together.', 'to pick.']] },
  { title: 'Procedure and strategy', intro: 'The tools that make passing harder: the filibuster, deadlines, and who shows up.', toys: [
    ['the filibuster', 'In the Senate, most bills need 60 votes to end debate, not 51.', 'to pick.'],
    ['must-pass deadlines', "Some bills can't be skipped, like funding the government before the money runs out.", 'to pick.'],
    ['absences', 'Members who miss the vote change how many you need.', 'to pick.'],
    ['redistricting', "Your district's lines are redrawn, and your voters change under you.", 'to pick.'],
    ['lobbying', 'Groups pay people to ask members for votes, and report what they spend.', 'to pick.']] },
  { title: 'Incentives', intro: 'What pushes members: the votes it takes, their own past, and where money hides.', toys: [
    ['the veto', 'The president can veto your bill. Overriding takes two-thirds of both rooms.', 'to pick.'],
    ['a thin majority', 'Your party holds only a few more seats, so a handful of no votes sinks you.', 'to pick.'],
    ['the Senate needs 60', 'With 60 needed, you have to win over some of the other party.', 'to pick.'],
    ['past votes', 'Votes you cast before follow you into every new one.', 'to pick.'],
    ['dark money', "Some money passes through groups that don't name their donors. That's where the trail ends.", 'to pick.']] },
  { title: 'Evidence', intro: 'Full size. From here the bill is real, not made up, and the numbers come from real roll calls and filings.', toys: [
    ['full size', 'The rooms grow to their real size: 435 in the House and 100 in the Senate.', 'to pick.'],
    ['motion to vacate', 'Members can force a vote to remove you as Speaker.', 'to pick.'],
    ['the full House count', 'You count all 435, and you need 218.', 'to pick.'],
    ['the Senate', 'You represent a whole state, for a six-year term.', 'to pick.'],
    ['party committees', 'Party committees move money from safe races to close ones.', 'to pick.']] },
  { title: 'Analysis', intro: 'Put it all together: predict what happens, and weigh the trade-offs.', toys: [
    ['the clock', 'Bills not passed by the end of the two-year session die and have to start over.', 'to pick.'],
    ['a rival leader', "The other party's leader works against you across the full House.", 'to pick.'],
    ['a must-pass bill', "Your party can't pass this one alone, so you need votes from the other side.", 'to pick.'],
    ['your public record', 'Your choices become a record, like the one this app shows for your rep.', 'to pick.'],
    ['the whole donor web', 'You trace every donor behind your rep and how they connect.', 'to pick.']] },
];

// Level q (0 = level 2) lives at steps 1020 + 10q: the intro, five toys, then a check.
export const levelBase = (q: number) => 1020 + q * 10;

const LEVEL_CHECKS = [
  'The House and Senate pass different versions of a bill. What happens next?',
  'Under a closed rule, how many changes can members offer on the floor?',
  'A bill has 55 votes in the Senate. Does it pass?',
  'Where does the money trail usually end?',
  'On a real party-line vote, how close was the margin?',
  'A must-pass bill is due Friday. Who breaks ranks to pass it?',
];

// Level 4 replaces its first four toys with real floor motions (the prototype's "Level 4" pass).
const LEVEL4_MOTIONS = ['Push a bill: cloture', 'Be the Speaker: suspension', 'Whip the votes: motion to table', 'Be the member: motion to recommit'];
const LEVEL4_INTRO = 'Same five toys, now with real floor motions: the short procedural votes that often decide a bill before its final vote.';

const levelSteps: Step[] = LEVELS.flatMap((level, q) => {
  const base = levelBase(q);
  const motions = q === 2;
  return [
    { n: base, h: `Going deeper: ${level.title.toLowerCase()}`, body: `<p>${motions ? LEVEL4_INTRO : level.intro}</p>` },
    ...(motions ? LEVEL4_MOTIONS.map((h, j): Step => ({ n: base + 1 + j, h, toy: 'level4' })) : []),
    ...level.toys.slice(motions ? 4 : 0).map(([rule, line, real], k): Step => {
      const j = motions ? k + 4 : k;
      return {
        n: base + 1 + j,
        h: `${TOY_NAMES[j]}: ${rule}`,
        body: `<p>${line}</p>`,
        toy: 'choice',
        placeholder: `real moment: ${real}`,
      };
    }),
    { n: base + 6, h: 'Check: predict, then reveal', toy: motions ? 'level4' : 'choice', body: `<p>${LEVEL_CHECKS[q]}</p>` },
  ];
});


const chapters: Step[] = [
  { n: 200, h: 'Chapter 2: How do they get and keep the job?', body: '<p>Every member has to win their seat, and win it again.</p>' },
  { n: 201, h: 'Districts', body: '<p>Each House member is chosen by one district. How the lines are drawn shapes who can win.</p>' },
  { n: 202, h: 'Primaries come first', body: "<p>Before the general election, a member often has to win their own party's primary. A challenger from their own side can end a career.</p>" },
  { n: 203, h: 'Run for the seat', toy: 'run' },
  { n: 204, h: 'Now it turns real', body: "<p>How close was your rep's last primary, and their last general?</p>", placeholder: "your rep's vote share in their last primary and general, from official results." },
  { n: 205, h: 'Check: predict, then reveal', toy: 'run' },
  { n: 300, h: 'Chapter 3: Who pays them, and what does it buy?', body: '<p>This is the money story in depth, the heart of The Receipts.</p>' },
  { n: 301, h: 'Outside spending', body: '<p>Some money never touches the campaign. Outside groups spend it on ads for a member or against their opponent.</p>' },
  { n: 302, h: 'Lobbying', body: '<p>Groups also pay lobbyists to ask members for votes. Those reports are public too.</p>' },
  { n: 303, h: 'Follow the money, deeper', toy: 'paths' },
  { n: 304, h: 'Now it turns real', body: '<p>How much outside money was spent for or against your rep in their last race?</p>', placeholder: 'outside spending for and against your rep, from FEC independent expenditure filings.' },
  { n: 305, h: 'Check: predict, then reveal', toy: 'paths' },
  { n: 400, h: 'Chapter 4: What do they control?', body: '<p>Congress holds the money. Every dollar the government spends has to pass Congress first.</p>' },
  { n: 401, h: 'Spending bills', body: '<p>Each year Congress has to pass bills to fund the government.</p>' },
  { n: 402, h: 'Shutdowns and the debt limit', body: "<p>If those bills don't pass in time, parts of the government shut down. The debt limit is a separate fight over paying bills already owed.</p>" },
  { n: 403, h: 'Pass a budget', toy: 'budget' },
  { n: 404, h: 'Now it turns real', body: '<p>When did the government last shut down, and how did your rep vote on the deal that ended it?</p>', placeholder: "the most recent shutdown, its dates, and your rep's vote on the bill that reopened the government." },
  { n: 405, h: 'Check: predict, then reveal', toy: 'budget' },
  { n: 500, h: 'Chapter 5: Who checks them?', body: "<p>Congress isn't alone. The president and the courts can stop it, and it can check them back.</p>" },
  { n: 501, h: 'The veto', body: '<p>The president can veto a bill. Congress can override with two-thirds of both rooms.</p>' },
  { n: 502, h: 'Courts and oversight', body: '<p>Courts can strike down a law. Congress holds hearings to watch the rest of the government.</p>' },
  { n: 503, h: 'The veto fight', toy: 'veto' },
  { n: 504, h: 'Now it turns real', body: '<p>How often have vetoes been overridden, and how did your rep vote on the last attempt?</p>', placeholder: "the count of vetoes and overrides in recent Congresses, and your rep's vote on the last override attempt." },
  { n: 505, h: 'Check: predict, then reveal', toy: 'veto' },
  { n: 600, h: 'Chapter 6: What about closer to home?', body: '<p>Your state and your town make many of the laws you feel most.</p>' },
  { n: 601, h: 'State government', body: '<p>Most states have their own two-room legislature and a governor.</p>' },
  { n: 602, h: 'Local government', body: "<p>City councils, county boards and school boards run what's closest to you.</p>" },
  { n: 603, h: 'Who handles it?', toy: 'levels' },
  { n: 604, h: 'Now it turns real', body: '<p>Who represents you in your state legislature and on your city council?</p>', placeholder: 'your state lawmakers and local officials, from your address.' },
  { n: 605, h: 'Check: predict, then reveal', toy: 'levels' },
  { n: 700, h: 'Chapter 7: Is it working?', body: '<p>The last chapter weighs the whole system, with evidence on every side.</p>' },
  { n: 701, h: 'Polarization', body: '<p>The two parties vote further apart than they did decades ago.</p>', placeholder: 'needs a sourced chart.' },
  { n: 702, h: 'Representation and reform', body: '<p>Who gets heard, and what people propose to change, from term limits to how districts are drawn.</p>' },
  { n: 703, h: 'Weigh a reform', toy: 'reform' },
  { n: 704, h: 'Now it turns real', body: "<p>What has your state tried, and what does your rep say about it?</p>", placeholder: "your state's rules on district maps, term limits and public financing, plus your rep's stated position, dashed as a statement." },
  { n: 705, h: 'Check: predict, then reveal', toy: 'reform' },
  { n: 800, h: 'Now judge your own rep', body: '<p>You can read the record now. Does your rep deserve another term?</p>', placeholder: 'hands off to the verdict.' },
];

// Reading order. Level steps sit between "Going deeper" (27) and chapter 2.
export const STEPS: Step[] = [...chapterOne, ...levelSteps, ...chapters];
export const ORDER: number[] = STEPS.map((step) => step.n);
export const FIRST = ORDER[0];

export function stepByNumber(n: number): Step | undefined {
  return STEPS.find((step) => step.n === n);
}

// The seven chapters, for the chapter map picture.
export const CHAPTERS = [
  'How does Congress work?',
  'How do they get and keep the job?',
  'Who pays them, and what does it buy?',
  'What do they control?',
  'Who checks them?',
  'What about closer to home?',
  'Is it working?',
];

// "Jump to" links in the header note.
export const JUMPS: { label: string; to: number | 'last' }[] = [
  { label: 'where I stopped', to: 'last' },
  { label: 'Read the floor', to: 160 },
  { label: 'Level 4', to: levelBase(2) },
];
