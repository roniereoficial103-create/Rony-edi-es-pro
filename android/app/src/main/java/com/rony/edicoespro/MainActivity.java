package com.rony.edicoespro;
import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.net.Uri;
import android.webkit.*;
import android.widget.*;
public class MainActivity extends Activity {
 private ValueCallback<Uri[]> picker;
 @Override public void onCreate(Bundle state){
  super.onCreate(state);
  LinearLayout layout=new LinearLayout(this);layout.setOrientation(1);
  EditText url=new EditText(this);url.setHint("https://servidor-do-estudio");
  Button connect=new Button(this);connect.setText("Conectar ao estúdio");
  WebView web=new WebView(this);web.getSettings().setJavaScriptEnabled(true);web.getSettings().setAllowFileAccess(false);web.getSettings().setAllowContentAccess(false);
  web.setWebViewClient(new WebViewClient());
  web.setWebChromeClient(new WebChromeClient(){@Override public boolean onShowFileChooser(WebView w,ValueCallback<Uri[]> cb,FileChooserParams p){if(picker!=null)picker.onReceiveValue(null);picker=cb;try{startActivityForResult(p.createIntent(),7);return true;}catch(Exception e){picker=null;cb.onReceiveValue(null);return false;}}});
  connect.setOnClickListener(v->{Uri u=Uri.parse(url.getText().toString().trim());if("https".equals(u.getScheme())&&u.getHost()!=null)web.loadUrl(u.toString());else url.setError("Informe uma URL HTTPS");});
  layout.addView(url);layout.addView(connect);layout.addView(web,new LinearLayout.LayoutParams(-1,0,1));setContentView(layout);
 }
 @Override protected void onActivityResult(int r,int c,Intent data){super.onActivityResult(r,c,data);if(r==7&&picker!=null){picker.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(c,data));picker=null;}}
}