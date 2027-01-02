<template>
  <div class="tools">
    <UploadModal
      @register="registerUploadModal"
      :datasetType="props.datasetType"
      :id="(id as unknown as number)"
      @closeUpload="handleCloseUploadModal"
    />
    <ProgressModal
      @resetMoelResult="emits('resetMoelResult')"
      v-bind="progressModalPa"
      @register="registerProgressModal"
      :datasetType="props.datasetType"
      :id="(id as unknown as number)"
      @visibleChange="handleProgressVisible"
      @fetchList="reloadList"
    />
    <div class="wrapper">
      <div class="actions">
        <VirtualTab :list="tabList" />
      </div>
      <div style="margin-left: 10px; flex: 1" class="view-actions">
        <Input
          style="margin: 0 15px; flex: 1"
          size="large"
          autocomplete="off"
          v-model:value="searchName"
          :placeholder="t('business.ontology.searchForm.searchItems')"
        >
          <template #prefix>
            <Icon icon="ic:twotone-manage-search" style="color: #aaa" size="16" />
          </template>
        </Input>
        <Button type="primary" @click="handleOpenUpload" :size="ButtonSize.LG" noBorder>
          {{ t('business.datasetContent.upload') }}
        </Button>
        <!-- Opens the editor of VAM on a task of this person, see AnnotateData.vue -->
        <Button
          v-if="props.datasetType !== datasetTypeEnum.TEXT"
          class="ml-2"
          type="primary"
          noBorder
          @click="emits('label')"
          :size="ButtonSize.LG"
        >
          Annotate
        </Button>
      </div>
    </div>

    <div class="wrapper">
      <div class="actions" v-if="props.pageType != PageTypeEnum.frame">
        <Dropdown placement="bottomLeft" trigger="click">
          <button type="button" class="actionSelect">
            <span class="label">
              <span class="count">{{ selectedList.length }}</span>
              <span class="tips">
                Selected
                <Icon icon="ri:arrow-down-s-fill" />
              </span>
            </span>
          </button>
          <template #overlay>
            <Menu>
              <template
                v-for="(item, index) in pageType === PageTypeEnum.frame
                  ? actionListFrame
                  : datasetType === datasetTypeEnum.IMAGE
                  ? actionImageList
                  : actionList"
                :key="item.text"
              >
                <Authority :value="item.permission ? [item.permission] : undefined">
                  <Menu.Item
                    @click="
                    () => {
                      emits(item.function as any);
                    }
                  "
                    :disabled="
                      (selectedList.length === 0 && index > 1) ||
                      (item.isDisabledFlag && flagReactive[item.isDisabledFlag])
                    "
                  >
                    <div class="action-item">
                      <Icon v-if="item.icon" style="color: #087568" size="20" :icon="item.icon" />
                      <img width="20" height="20" v-if="item.img" :src="item.img" alt="" />
                      <span style="display: inline-block; margin-left: 5px">{{ item.text }} </span>
                    </div>
                  </Menu.Item>

                </Authority>
                <Divider v-if="item.hasDivider" style="margin: 5px" />
              </template>
            </Menu>
          </template>
        </Dropdown>
        <!-- <div class="check">
          <Checkbox class="small" :checked="showAnnotation" @change="onShowAnnotation" />
          <span class="inline-block ml-2">Preview annotation objects</span>
        </div> -->
      </div>
      <slot name="scene"></slot>
      <!-- <div class="view-actions" v-if="false">
        <div class="num-wrapper">
          <div class="num-input">1000</div>
          <div class="num-count">/10000</div>
        </div>
        <div class="utils-wrapper">
          <div class="silder">
            <Slider :value="sliderValue" @change="setSlider" :min="1" :max="8" />
          </div>
        </div>
      </div> -->
      <div class="wrapper-right flex items-center">
        <div class="sliderContent">
          <div class="slider">
            <Slider
              v-model:value="cardSliderValue"
              :min="200"
              :max="cardMaxSliderWidth || 900"
              step="4"
            />
          </div>
          <button type="button" class="icon-button" aria-label="Reset the card size" title="Reset the card size" @click="cardResetWidth"><SvgIcon name="screen" /></button>
        </div>

        <UnLock @fetchList="reloadList" />

        <div class="view-tag mr-2" v-if="dataId">
          <Icon icon="mdi:filter-minus" />
          Filtering by selected data
          <button type="button" class="icon-button" aria-label="Remove this filter" title="Remove this filter" @click="handleDeleteDataId"><Icon icon="material-symbols:close" /></button>
        </div>
        <button type="button" class="icon-button bg-white" aria-label="Reload" title="Reload" @click="reloadList">
          <SvgIcon name="reload" />
        </button>
      </div>
    </div>
  </div>
</template>
<script lang="ts" setup>
  import { ref, unref, defineProps, computed, watch, defineEmits, reactive } from 'vue';
  // import emitter from 'tiny-emitter/instance';
  // import { LoadingOutlined } from '@ant-design/icons-vue';
  import UnLock from './UnLock.vue';
  import { useI18n } from '/@/hooks/web/useI18n';
  import { useRoute } from 'vue-router';
  import { RouteChildEnum } from '/@/enums/routeEnum';
  import {
    Dropdown,
    Menu,
    Divider,
    Input,
    Slider,
  } from 'ant-design-vue';
  import Icon, { SvgIcon } from '/@/components/Icon/index';
  import { Button, ButtonSize } from '/@@/Button';
  import { VirtualTab } from '/@@/VirtualTab';

  import { useModal } from '/@/components/Modal';
  import UploadModal from './upload/UploadModal.vue';
  import ProgressModal from './upload/ProgressModal.vue';
  import { actionList, actionListFrame, actionImageList, PageTypeEnum } from './data';
  import {
    dataTypeEnum,
    datasetTypeEnum,
    UploadSourceEnum,
  } from '/@/api/business/model/datasetModel';

  import Data from '/@/assets/svg/tags/data.svg';
  import DataActive from '/@/assets/svg/tags/dataActive.svg';
  import Ontology from '/@/assets/svg/tags/ontology.svg';
  import OntologyActive from '/@/assets/svg/tags/ontologyActive.svg';
  import { Authority } from '/@/components/Authority';
  import { onMounted } from 'vue';

  const makeFrameDisable = ref<boolean>(false);
  const flagReactive = reactive({
    makeFrameDisable,
  });
  const { query } = useRoute();
  const { id, dataId } = query;
  const { t } = useI18n();

  const searchName = computed({
    get() {
      return props.name;
    },
    set(value) {
      emits('update:name', value);
    },
  });

  const tabList: any = ref([
    {
      name: t('business.datasetContent.data'),
      url: RouteChildEnum.DATASETS_DATA,
      active: true,
      icon: Data,
      activeIcon: DataActive,
    },
    {
      name: t('business.ontology.ontology'),
      url: RouteChildEnum.DATASETS_CLASS,
      params: { id: id },
      icon: Ontology,
      activeIcon: OntologyActive,
    },
  ]);

  const props = defineProps<{
    name: string;
    sliderValue: number;
    setSlider: (val) => void;
    selectedList: string[];
    dataList: any[];
    pageType: PageTypeEnum | undefined;
    datasetType: datasetTypeEnum | undefined;
    cardMaxSliderWidth: number;
    cardResetWidth: (val) => void;
    cardSliderWidthValue: number;
  }>();

  onMounted(() => {
    if (props?.datasetType === datasetTypeEnum.TEXT) {
      tabList.value = tabList.value.map((item) => {
          if (item.name === t('business.ontology.ontology')) {
            return { ...item, url: RouteChildEnum.DATASETS_CLASSIFICATION };
          } else {
            return { ...item };
          }
        });
    }
  });

  watch(props, (curr) => {
    const data = unref(props.dataList).filter((item) => {
      return curr.selectedList.some((record) => record === item.id);
    });
    makeFrameDisable.value = !data.every((item) => {
      return item.type === dataTypeEnum.SINGLE_DATA;
    });
  });

  const emits = defineEmits([
    'handleSelectAll',
    'handleUnselectAll',
    'fetchList',
    'handleMakeFrame',
    'handleMultipleFrame',
    'handleDelete',
    'handleUngroup',
    'handleMerge',
    'label',
    'update:name',
    'update:cardSliderWidthValue',
    'resetMoelResult',
  ]);

  const reloadList = () => {
    emits('fetchList');
  };

  /** Upload */
  const [registerUploadModal, { openModal: openUploadModal, closeModal: closeUploadModal }] =
    useModal();
  const handleOpenUpload = () => {
    openUploadModal(true, {});
  };
  const [registerProgressModal, { openModal: openProgressModal }] = useModal();

  const fileList = ref<any[]>([]);
  const uploadUrl = ref<string>('');
  let progressModalPa = reactive({
    resultType: undefined,
    modelId: undefined,
    dataFormat: undefined,
  });
  const handleCloseUploadModal = (data, { source, resultType, modelId, dataFormat }) => {
    if (source == UploadSourceEnum.LOCAL) {
      fileList.value = data;
      openProgressModal(true, { fileList: fileList.value, source: source });
    } else if (source == UploadSourceEnum.URL) {
      uploadUrl.value = data;
      openProgressModal(true, { uploadUrl: uploadUrl.value, source: source });
    }
    progressModalPa.resultType = resultType;
    progressModalPa.modelId = modelId;
    progressModalPa.dataFormat = dataFormat;
    closeUploadModal();
  };
  // Reset fileList after ProgressModal closed
  const handleProgressVisible = (visible: boolean) => {
    if (!visible) {
      fileList.value = [];
      uploadUrl.value = '';
    }
  };

  const cardSliderValue = computed({
    get() {
      return props.cardSliderWidthValue;
    },
    set(value) {
      emits('update:cardSliderWidthValue', value);
    },
  });

  const handleDeleteDataId = () => {
    window.location.replace(window.location.href.split('?')[0] + `?id=${id}`);
  };
</script>
<style lang="less" scoped>
  @import url('../index.less');
</style>
