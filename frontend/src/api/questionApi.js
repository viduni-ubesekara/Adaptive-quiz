import axiosInstance from './axiosInstance';

export const generateQuestionsFromPDF = async ({ pdf, lessonId, conceptTag, numQuestions }) => {
  const formData = new FormData();
  formData.append('pdf', pdf);
  formData.append('lessonId', lessonId);
  formData.append('conceptTag', conceptTag || 'General');
  formData.append('numQuestions', String(numQuestions || 9));

  const res = await axiosInstance.post('/questions/generate', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 660_000,
  });
  return res.data;
};
