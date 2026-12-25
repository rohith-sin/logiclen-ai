/** Own work in progress, in memory only, so leaving a problem or playing the example loses nothing. */
export interface Draft {
  explanation: string;
  code: string;
}

export const drafts = new Map<string, Draft>();
