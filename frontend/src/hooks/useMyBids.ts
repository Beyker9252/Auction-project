import type { Lot } from '../types.ts'

//Хук оставлен как костыль после переписывания бекэнда, чтобы не переписывать фронт
export function useMyBids(userId: string | undefined) {
  return {
    isLeading: (lot: Lot) => Boolean(userId && lot.bidder_id === userId),
    //Пустая функция, чтобы не сломать код там, где она вызывается при ставке
    remember: (_lotId: number, _amount: number) => {},
  }
}
