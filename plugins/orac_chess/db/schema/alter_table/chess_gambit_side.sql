--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 04-Dec-2026
-- Description: Store the offering side before installing dependent writers.
-- Purpose: Permit historical sparse catalogue replay before reviewed assignments are applied.
-- Usage: Managed Chess plugin deployment through db/liquibase/pluginController.xml.
--changeset clive:orac_chess_gambit_side_2026_12_04 context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:MARK_RAN onError:HALT
--precondition-sql-check expectedResult:0 select count(*) from all_tab_columns where owner='ORAC_CHESS' and table_name='CHESS_GAMBIT' and column_name='GAMBIT_SIDE'
alter table orac_chess.chess_gambit add (
  gambit_side varchar2(1 char) constraint chs_gmb_side_ck check (gambit_side in ('W','B'))
);
--rollback empty

--changeset clive:orac_chess_gambit_side_comment_2026_12_04 context:plugin,prod labels:plugin stripComments:false runOnChange:true
comment on column orac_chess.chess_gambit.gambit_side is 'Colour making the gambit offer: W for White, B for Black.';
-- Retain assignments and their corresponding catalogue baselines on rollback.
--rollback empty
