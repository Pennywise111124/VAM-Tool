import { IClassification } from './class';
import { IDoing } from './common';
import { ITeam, IUser } from './user';

/** What the header shows about a VAM task */
export interface IVamState {
  taskId: string;
  kind: string;
  taskRev: number;
  editing: boolean;
  message: string;
  canRetake: boolean;
  asking: boolean;
  stale: boolean;
  unconfirmed: boolean;
  savedAt: string;
}

export interface IBSState {
  vam?: IVamState;
  user: IUser;
  team: ITeam;
  // config: IGlobalConfig;

  doing: IDoing;
  blocking: boolean;

  query: Record<string, any>;

  recordId: string;
  datasetId: string;
  classifications: IClassification[];

  // fitler
  activeSource: string[];
  filterClasses: string[];
}
