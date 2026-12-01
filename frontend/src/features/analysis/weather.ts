import type { Weather } from './api'

/** 前半と後半が同じなら「晴れ」、違えば「晴れのち曇り」 */
export function weatherLabel({ first, second }: Weather): string {
  return first === second ? first : `${first}のち${second}`
}
