#include <stdio.h>

int main(void) {
    char word[21], head[21];
    int i = 0;
    scanf("%20s", word);
    while (i < 3 && word[i] != '\0') {
        head[i] = word[i];
        i++;
    }
    head[i] = '\0';
    printf("%s\n", head);
    return 0;
}
