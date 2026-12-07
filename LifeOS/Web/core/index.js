// LifeOS core — порт Swift-пакета LifeOSCore на JavaScript (ES-модули, без зависимостей).
// Работает в Node 22+ и в Safari (iOS 17+). Часовой пояс — локальный, неделя начинается с понедельника.

export { uuid, clone, deepEqual, toDate } from './util.js';
export * from './text.js';
export * from './model.js';
export * from './format.js';
export * from './db.js';
export * from './operations.js';
export * from './datetime.js';
export * from './command.js';
export * from './parser.js';
export * from './classifier.js';
export * from './resolver.js';
export * from './effects.js';
export * from './search.js';
export * from './engine.js';
export * from './session.js';
export * from './reconciler.js';
export * from './notifications.js';
