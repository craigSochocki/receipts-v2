// Levels 2 to 7 of chapter one: each toy adds one rule and asks for one choice, then says what it led to.
// The prototype's inventions, teaching fiction with rooms of 9; the real moment for each is still to come.

export type ChoicePicture =
  | { kind: 'room'; start: number; colour?: 'sen'; label?: string }
  | { kind: 'two'; start: [number, number] }
  | { kind: 'row'; labels: string[] }
  | { kind: 'pulls'; labels: string[] }
  | { kind: 'big' };

// [button, what happened, what the picture shows after: yes votes, [House, Senate], a lit box, or hurt pulls]
export type Option = [string, string, number | [number, number] | number[]];

export interface ChoiceToy {
  q: string;
  picture: ChoicePicture;
  options: Option[];
}

const K = ' Keep scrolling.';

export const CHOICES: Record<number, ChoiceToy> = {
  // Level 2: the parts and steps
  1021: { picture: { kind: 'two', start: [6, 6] }, q: 'The Senate passed your bill with its own changes. Both rooms have to pass the exact same text. What do you do?', options: [["Accept the Senate's version", 'The House passes it 5 to 4. It goes to the president, but without your change.' + K, [5, 6]], ['Insist on the House version', "The Senate won't budge, 4 of 9. The bill dies between the rooms.", [6, 4]], ['Meet in the middle', 'A few members from each room write one version. Both rooms pass it, 6 and 6.' + K, [6, 6]]] },
  1022: { picture: { kind: 'room', start: 5 }, q: 'You skipped a bill, and 5 of 9 members signed a petition to force a vote on it. What do you do?', options: [['Call the vote yourself', 'You set the timing, and it passes. You kept control of the floor, but the bill you skipped is moving.' + K, 5], ['Talk two signers out of it', 'It costs two favors. The petition falls to 3 and the bill stays in the pile, for now.' + K, 3], ['Ignore it', 'The petition forces the vote anyway. It passes, and the House watches you lose control of the floor.' + K, 5]] },
  1023: { picture: { kind: 'room', start: 6 }, q: 'You have 6 promised yes votes, but 2 of them are soft. Checking a soft yes costs a favor.', options: [['Trust them all', 'One soft yes flips while the vote is open. 5 of 9, and your bill fails.', 5], ['Check both', 'Two favors spent. One was about to flip, and you win them back. 6 of 9, it passes.' + K, 6], ['Check one', 'One favor spent, on the firm one. The other flips. 5 of 9, it fails.', 5]] },
  1024: { picture: { kind: 'pulls', labels: ['District', 'Party', 'Donors', 'Challenger'] }, q: 'A challenger from your own party is lining up. Your district wants yes; your party and donors want no.', options: [['Vote yes', 'Your district is happy. Party activists start backing your challenger.' + K, [1, 2, 3]], ['Vote no', 'Your party is happy. Your challenger says you ignored home.' + K, [0, 3]]] },
  1025: { picture: { kind: 'row', labels: ['Group', 'Campaign', 'Own ads'] }, q: 'A group wants to help you win. It can give to your campaign, capped and filed under your name, or run its own ads.', options: [['Give to the campaign', 'The gift is capped and shows up on your filings, one tap from your name.' + K, 1], ['Run its own ads', "No cap. It can't plan the ads with you, but you benefit, and it's filed apart from your campaign as outside spending." + K, 2]] },
  // Level 3: rules and numbers
  1031: { picture: { kind: 'room', start: 5 }, q: 'Your bill goes to the floor. Under an open rule anyone can offer changes. Under a closed rule no one can. Which do you ask for?', options: [['Open rule', 'Members add 3 changes. One guts your bill, and it passes 5 to 4 in its new form.', 5], ['Closed rule', 'No changes. Your bill passes as written, 5 to 4. The other side calls it unfair.' + K, 5]] },
  1032: { picture: { kind: 'room', start: 6 }, q: 'As Speaker you set the rule: how long debate runs and which changes are allowed. Your party wants a tax cut added to the bill.', options: [['Allow the tax cut', 'Your party is pleased. One moderate drops off, 5 of 9. It still passes.' + K, 5], ['Block it', 'The bill stays clean and passes 6 of 9, but 3 in your party are upset.' + K, 6], ['Allow every change', "Debate runs for days. The week's other bills get no time.", 4]] },
  1033: { picture: { kind: 'room', start: 4 }, q: "The other party's whip is working the same 2 wavering members you are. You have 2 favors. You need 6.", options: [['Both favors on one member', 'You lock one in. The rival wins the other. 6 of 9, it passes.' + K, 6], ['One favor each', 'The rival outbids you on both. 5 of 9, it fails.', 5]] },
  1034: { picture: { kind: 'row', labels: ['Spending', 'Your issue', 'Minor'] }, q: 'Which committee seat do you ask for?', options: [['Spending', 'You help decide what the government funds. Projects for your district get easier, and donors call more.' + K, 0], ["Your district's big issue", 'Bills your district cares about start in your room.' + K, 1], ['A minor committee', 'Quieter. Fewer bills, fewer donors calling.' + K, 2]] },
  1035: { picture: { kind: 'row', labels: ['Givers', 'Bundler', 'Campaign'] }, q: 'Twenty people from one company each give $1,000. Someone gathers the checks and hands them over together. Where does it show?', options: [['Look at the gifts', 'Each gift is filed under its own giver, with their employer.' + K, 0], ['Look at the bundler', 'The person who gathered them is filed only in some cases, like when they are a lobbyist.' + K, 1]] },
  // Level 4: the dollar's turn (the other four are the floor motions)
  1045: { picture: { kind: 'row', labels: ['Group', 'Lobbyist', 'Member'] }, q: 'A group pays a lobbyist to ask members for a vote. What can you see?', options: [['The lobbying report', 'Each quarter it names the client, the lobbyist, the issue and how much was spent. It never says how anyone voted.' + K, 1], ["The member's vote", 'The roll call shows the vote. Lining the two up is a match, not proof of why.' + K, 2]] },
  // Level 5: incentives
  1051: { picture: { kind: 'two', start: [6, 5] }, q: 'The president vetoes your bill. Overriding takes two-thirds of both rooms, 6 of 9 in each.', options: [['Change it to win a senator', '6 and 6. The veto is overridden.' + K, [6, 6]], ['Call the override as is', 'The Senate has 5 of 9. The veto stands.', [6, 5]]] },
  1052: { picture: { kind: 'room', start: 5 }, q: 'Your party holds 5 of 9 seats, so every one counts. One member wants a project for their district before voting yes.', options: [['Add the project', '5 of 9, it passes. Other members now ask for projects too.' + K, 5], ['Refuse', '4 of 9, it fails.', 4]] },
  1053: { picture: { kind: 'room', start: 5, colour: 'sen', label: 'Senate room' }, q: "All 5 of your party's senators are with you. You need 6 to end debate.", options: [['Trade a change for one of theirs', '6 of 9. Debate ends and the bill passes.' + K, 6], ['Push it as is', '5 of 9. Debate goes on and the bill stalls.', 5]] },
  1054: { picture: { kind: 'pulls', labels: ['District', 'Your record'] }, q: 'Two years ago you voted against a bill like this one. Now your district wants it.', options: [['Vote yes', 'Your district is happy. An opponent runs an ad on your switch.' + K, [1]], ['Vote no', 'Your record stays the same. Your district is unhappy.' + K, [0]]] },
  1055: { picture: { kind: 'row', labels: ['Ad', 'Group', 'Nonprofit', '?'] }, q: 'An ad attacks your opponent. Follow who paid for it.', options: [['Follow the trail', "The ad was paid for by a group, which filed it. The group's money came from a nonprofit that doesn't have to name its donors. That's where the trail ends." + K, 3]] },
  // Level 6: evidence, full size
  1061: { picture: { kind: 'big' }, q: 'The rooms grow to their real size: 435 in the House and 100 in the Senate. How many votes does the House need now?', options: [['Count it', 'A majority of 435 is 218. Same rules, bigger numbers.' + K, 0]] },
  1062: { picture: { kind: 'room', start: 5 }, q: 'A few members force a vote to remove you as Speaker. You need a majority to keep the job.', options: [['Make a deal with the other party', 'They save you, and your own party is angry.' + K, 6], ['Count on your own party', 'A few of yours vote to remove you. You lose the job.', 4]] },
  1063: { picture: { kind: 'big' }, q: 'You need 218. Your party has 220, and 4 of them are wavering.', options: [['Work the 4', 'You win 2. 218 exactly. It passes with no room to spare.' + K, 0], ['Find votes across the aisle', 'A change wins 10 from the other party, and you lose 3 of yours. 227, it passes.' + K, 0]] },
  1064: { picture: { kind: 'pulls', labels: ['Your state', 'Party', 'Next election'] }, q: "You're a senator now: a whole state, a six-year term. Your state is split on this vote.", options: [['Vote with your party', 'Your party is happy. Your next election is years away, and voters may forget.' + K, [0]], ['Vote with the larger part of your state', 'Your party is unhappy, but you can point to home.' + K, [1]]] },
  1065: { picture: { kind: 'row', labels: ['Safe seat', 'Close race'] }, q: "Your party's campaign committee has money left. Where does it go?", options: [['A safe seat', 'Mostly wasted. That seat was never in doubt.', 0], ['A close race', 'It goes where it can change who wins.' + K, 1]] },
  // Level 7: analysis
  1071: { picture: { kind: 'room', start: 5 }, q: 'The two-year session ends in a week. Your bill passed the House but not the Senate.', options: [['Attach it to a must-pass bill', 'It rides along and becomes law.' + K, 6], ['Wait for a Senate vote', 'No time. The session ends, and the bill has to start over.', 4]] },
  1072: { picture: { kind: 'two', start: [6, 4] }, q: "The other party's leader offers a deal: their bill gets a vote if yours does.", options: [['Take the deal', 'Both pass. Some on your side grumble.' + K, [6, 6]], ['Refuse', 'They block yours in the Senate.', [6, 4]]] },
  1073: { picture: { kind: 'room', start: 4 }, q: "Funding runs out Friday. Four of your own will vote no, so your party can't pass it alone.", options: [['Win votes from the other side', 'A change wins 2. 6 of 9, the government stays open.' + K, 6], ['Pass it with your party only', '4 of 9. Funding lapses and parts of the government shut down.', 4]] },
  1074: { picture: { kind: 'row', labels: ['Votes', 'Money', 'Promises'] }, q: 'Your choices became a record. Which part would a voter look at first?', options: [['Votes', 'Every roll call is public.' + K, 0], ['Money', 'Every gift over $200 is filed.' + K, 1], ['Promises', 'What you said, checked against what you did.' + K, 2]] },
  1075: { picture: { kind: 'row', labels: ['Donors', 'PACs', 'Groups', 'Your rep'] }, q: 'Trace every donor behind a member.', options: [['Start with the biggest', 'The web shows who gives directly, who gives through PACs, and where groups stand between.' + K, 3]] },
};

export interface LevelCheck {
  q: string;
  options: string[];
  answer: number;
  why: string;
}

export const LEVEL_CHECKS: Record<number, LevelCheck> = {
  1026: { q: 'The House and Senate pass different versions of a bill. What happens next?', options: ['The House version wins', 'They have to agree on one text', 'The president picks'], answer: 1, why: 'Both rooms must pass the exact same words.' },
  1036: { q: 'Under a closed rule, how many changes can members offer on the floor?', options: ['None', 'Up to 3', 'As many as they like'], answer: 0, why: 'A closed rule allows no changes on the floor.' },
  1056: { q: 'Your party holds 5 of 9 seats. How many of your own can you lose and still pass a bill alone?', options: ['None', 'One', 'Two'], answer: 0, why: 'With 5 of 9, losing even one leaves you short.' },
  1066: { q: 'How many votes does a bill need in a full House of 435?', options: ['100', '218', '290'], answer: 1, why: '218, a majority of 435, when every seat is filled.' },
  1076: { q: 'A must-pass bill is due Friday and your party is split. What usually happens?', options: ['It fails', 'Some of the other party help pass it', 'The deadline moves by itself'], answer: 1, why: 'Must-pass bills usually pass with help from both sides.' },
};

// Saved answers: step number to option index, and "c<step>" to a check guess.
export type ChoiceState = Record<string, number>;
