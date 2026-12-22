// The published roll calls and House seats, fetched once per page however many /learn islands read them.
import { loadScreen } from '../data';
import type { RollCallLine, SeatLine, StoryScreen, VotesScreen } from '../screens.generated';
import { houseSeats } from './toys/rep';

let votes: Promise<RollCallLine[]> | null = null;

export function loadVotes(): Promise<RollCallLine[]> {
  votes ??= loadScreen<VotesScreen>('votes.json').then(({ screen }) => screen.roll_calls);
  return votes;
}

let house: Promise<SeatLine[]> | null = null;

// In seating order. A failed load is forgotten, so the reader can try again.
export function loadHouse(): Promise<SeatLine[]> {
  house ??= loadScreen<StoryScreen>('story.json').then(({ screen }) => houseSeats(screen.congresses)).catch((error) => {
    house = null;
    throw error;
  });
  return house;
}
