export const RUMOUR = `SHOCKING: scientists have found a miracle cure they don't want you to know about!!!

This secret breakthrough cures all diseases, and the mainstream media won't tell you the truth. Doctors are furious about this outrageous, terrifying cover-up.

Wake up! You must share this before it's too late.`;

export const REPORT = `The city council voted 7 to 2 on Tuesday to extend the bus line to the northern suburbs. The extension will cost 48 million, according to the council's budget report published in March.

"Construction starts in the spring," transport director Maria Lopez told reporters after the meeting.

Two members voted against the plan and asked for a second estimate.`;

// What the server looks for, with a sentence that shows each one
export const CHECKS = [
  { label: 'Loaded wording', before: 'The council’s ', marked: 'outrageous', after: ' plan was approved.', why: 'The word tells you how to feel. Try the sentence without it.' },
  { label: 'Unnamed source', before: '', marked: 'Experts say', after: ' the bridge is unsafe.', why: 'Which experts? Look for a name, a study or a link.' },
  { label: 'Hidden-truth claim', before: 'It’s the story ', marked: 'they don’t want', after: ' you to read.', why: 'Suspicion stands in for evidence. Ask who else has reported it.' },
  { label: 'Pressure', before: '', marked: 'Share this', after: ' before it’s taken down.', why: 'You’re being hurried past the moment when you’d check.' },
  { label: 'Clickbait', before: '', marked: '7 secrets', after: ' your bank hides from you.', why: 'It teases when it could simply say what happened.' },
  { label: 'Absolute claim', before: 'The tea ', marked: 'cures all', after: ' known illnesses.', why: 'Real findings nearly always come with limits.' },
];
